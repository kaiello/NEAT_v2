"""R07-R09. Offline checks on the SAM source, without a cloud account."""
from pathlib import Path
import unittest

import yaml


def ref(name):
    return {"Ref": name}


def sub(value):
    return {"Fn::Sub": value}


def arn(name):
    return {"Fn::GetAtt": [name, "Arn"]}


NETWORK = {"ec2:CreateNetworkInterface", "ec2:DescribeNetworkInterfaces", "ec2:DescribeSubnets",
           "ec2:DeleteNetworkInterface", "ec2:AssignPrivateIpAddresses", "ec2:UnassignPrivateIpAddresses"}
JOBS = ("Ingest", "Index", "Search", "Source")
HEAD = sub("HEAD#${Scope}")
BUILD = sub("BUILD#${Scope}#*")


class LambdaTemplate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = yaml.safe_load((Path(__file__).parents[1] / "template.yaml").read_bytes())
        cls.resources = cls.template["Resources"]

    def typed(self, kind):
        return {k: v["Properties"] for k, v in self.resources.items() if v["Type"] == "AWS::" + kind}

    def test_separate_packages_and_required_settings(self):
        self.assertEqual(self.template["Transform"], "AWS::Serverless-2016-10-31")
        params = self.template["Parameters"]
        self.assertEqual(set(params), {
            "IngestImageUri", "Scope", "UserPoolArn", "Audience", "Neo4jUri",
            "GraphReadSecretArn", "GraphWriteSecretArn", "PrivateSubnetIds", "GraphSecurityGroupIds"})
        for setting in params.values():
            self.assertNotIn("Default", setting)
        self.assertIn("@sha256:[a-f0-9]{64}", params["IngestImageUri"]["AllowedPattern"])
        defaults = self.template["Globals"]["Function"]
        self.assertEqual(defaults["Architectures"], ["x86_64"])
        self.assertEqual(defaults["Environment"]["Variables"], {
            "NEAT_SCOPE": ref("Scope"), "NEAT_BUCKET": ref("Objects"), "NEAT_TABLE": ref("State")})
        jobs = self.typed("Serverless::Function")
        self.assertEqual(set(jobs), set(JOBS))
        for name, job in jobs.items():
            self.assertNotIn("Events", job)
            self.assertNotIn("FunctionUrlConfig", job)
            self.assertEqual(job["Role"], arn(name + "Role"))
            self.assertEqual(job["LoggingConfig"]["LogGroup"], ref(name + "Logs"))
            if name == "Ingest":
                self.assertEqual(job["PackageType"], "Image")
                self.assertEqual(job["ImageUri"], ref("IngestImageUri"))
                self.assertNotIn("CodeUri", job)
            else:
                self.assertEqual(job["Runtime"], "python3.12")
                self.assertEqual(job["CodeUri"], "out/reader.zip")
                self.assertEqual(job["Handler"], "neat.handlers." + name.lower())
            if name in ("Search", "Source"):
                env = job["Environment"]["Variables"]
                self.assertEqual(env["NEAT_AUDIENCE"], ref("Audience"))
                self.assertIn("UserPoolArn", str(env["NEAT_ISSUER"]))
        self.assertFalse(self.typed("Lambda::Url"))

    def test_only_graph_consumers_receive_private_network_and_scoped_secrets(self):
        pattern = "^" + self.template["Parameters"]["Neo4jUri"]["AllowedPattern"] + "$"
        for bad in ("bolt://host", "neo4j+ssc://host", "neo4j+s://user@host", "bolt+s://host/path"):
            self.assertNotRegex(bad, pattern)
        for good in ("neo4j+s://graph.internal", "bolt+s://graph.internal:7687"):
            self.assertRegex(good, pattern)
        assertion, = self.template["Rules"]["DifferentSecrets"]["Assertions"]
        self.assertEqual(assertion["Assert"], {"Fn::Not": [
            {"Fn::Equals": [ref("GraphReadSecretArn"), ref("GraphWriteSecretArn")]}]})
        for name, job in self.typed("Serverless::Function").items():
            env = job.get("Environment", {}).get("Variables", {})
            if name == "Ingest":
                self.assertNotIn("VpcConfig", job)
                self.assertFalse(env)
                continue
            self.assertEqual(job["VpcConfig"], {"SubnetIds": ref("PrivateSubnetIds"),
                                                "SecurityGroupIds": ref("GraphSecurityGroupIds")})
            secret = ref("GraphWriteSecretArn" if name == "Index" else "GraphReadSecretArn")
            self.assertEqual(env["NEAT_GRAPH_URI"], ref("Neo4jUri"))
            self.assertEqual(env["NEAT_GRAPH_SECRET"], secret)
            self.assertEqual(env.get("NEAT_SCOPE", ref("Scope")), ref("Scope"))

    def test_private_versioned_storage_and_tls(self):
        bucket = self.typed("S3::Bucket")["Objects"]
        self.assertEqual(bucket["VersioningConfiguration"]["Status"], "Enabled")
        self.assertEqual(bucket["PublicAccessBlockConfiguration"], dict.fromkeys(
            ("BlockPublicAcls", "BlockPublicPolicy", "IgnorePublicAcls", "RestrictPublicBuckets"), True))
        self.assertIn("BucketEncryption", bucket)
        policy = self.typed("S3::BucketPolicy")["Transport"]
        self.assertEqual(policy["Bucket"], ref("Objects"))
        deny, = policy["PolicyDocument"]["Statement"]
        self.assertEqual(deny["Effect"], "Deny")
        self.assertEqual(deny["Condition"], {"Bool": {"aws:SecureTransport": "false"}})
        self.assertEqual(deny["Resource"], [arn("Objects"), sub("${Objects.Arn}/*")])
        state = self.typed("DynamoDB::Table")["State"]
        self.assertEqual(state["KeySchema"], [{"AttributeName": "pk", "KeyType": "HASH"}])
        self.assertEqual(state["AttributeDefinitions"], [{"AttributeName": "pk", "AttributeType": "S"}])
        self.assertTrue(state["SSESpecification"]["SSEEnabled"])
        for key in ("Objects", "State", "Transport"):
            for attr in ("UpdateReplacePolicy", "DeletionPolicy"):
                self.assertEqual(self.resources[key][attr], "Retain")

    def test_each_role_has_only_its_scoped_actions(self):
        roles = self.typed("IAM::Role")
        self.assertEqual(set(roles), {name + "Role" for name in JOBS})
        self.assertFalse(self.typed("IAM::Policy"))
        for name in JOBS:
            role = roles[name + "Role"]
            self.assertNotIn("ManagedPolicyArns", role)
            trust, = role["AssumeRolePolicyDocument"]["Statement"]
            self.assertEqual(trust, {"Effect": "Allow", "Action": "sts:AssumeRole",
                                     "Principal": {"Service": "lambda.amazonaws.com"}})
            policy, = role["Policies"]
            grants = policy["PolicyDocument"]["Statement"]
            actions = {a: s for s in grants for a in s["Action"]}
            self.assertEqual(len(actions), sum(len(s["Action"]) for s in grants))
            self.assertTrue(all(s["Effect"] == "Allow" for s in grants))
            expected = {"logs:CreateLogStream", "logs:PutLogEvents", "s3:GetObjectVersion", "dynamodb:GetItem"}
            if name == "Ingest":
                expected.add("s3:PutObject")
                self.assertEqual(actions["s3:PutObject"]["Resource"], sub("${Objects.Arn}/artifacts/${Scope}/*"))
            if name in ("Ingest", "Index"):
                expected.add("dynamodb:PutItem")
            if name != "Ingest":
                expected.update(NETWORK | {"secretsmanager:GetSecretValue"})
                secret = ref("GraphWriteSecretArn" if name == "Index" else "GraphReadSecretArn")
                self.assertEqual(actions["secretsmanager:GetSecretValue"]["Resource"], secret)
                for action in NETWORK:
                    self.assertEqual(actions[action]["Resource"], "*")
                    self.assertEqual(actions[action]["Condition"], {"Null": {"lambda:SourceFunctionArn": "true"}})
            self.assertEqual(set(actions), expected)
            for action in ("logs:CreateLogStream", "logs:PutLogEvents"):
                self.assertEqual(actions[action]["Resource"], arn(name + "Logs"))
            self.assertCountEqual(actions["s3:GetObjectVersion"]["Resource"],
                                  [sub("${Objects.Arn}/" + prefix + "/${Scope}/*")
                                   for prefix in ("sources", "manifests", "artifacts")])
            for action in expected & {"dynamodb:GetItem", "dynamodb:PutItem"}:
                keys = [BUILD] if name == "Ingest" else [HEAD] if action == "dynamodb:PutItem" else [HEAD, BUILD]
                self.assertEqual(actions[action]["Resource"], arn("State"))
                self.assertEqual(actions[action]["Condition"], {
                    "ForAllValues:StringLike": {"dynamodb:LeadingKeys": keys},
                    "Null": {"dynamodb:LeadingKeys": "false"}})

    def test_only_the_two_authenticated_pilot_routes_can_invoke_readers(self):
        api = self.typed("Serverless::Api")["Api"]
        self.assertEqual(api["StageName"], "pilot")
        self.assertEqual(api["EndpointConfiguration"], "REGIONAL")
        self.assertEqual(api["BinaryMediaTypes"], ["application~1pdf"])
        self.assertEqual(api["Auth"], {"DefaultAuthorizer": "Readers",
                                      "Authorizers": {"Readers": {"UserPoolArn": ref("UserPoolArn")}}})
        paths = api["DefinitionBody"]["paths"]
        routes = {"Search": ("post", "/v1/search"), "Source": ("get", "/v1/source/{evidence}")}
        self.assertEqual(set(paths), {path for _, path in routes.values()})
        permissions = self.typed("Lambda::Permission")
        self.assertEqual(len(permissions), 2)
        for name, (method, path) in routes.items():
            self.assertEqual(set(paths[path]), {method})
            op = paths[path][method]
            self.assertNotIn("security", op)  # SAM applies the default authorizer.
            proxy = op["x-amazon-apigateway-integration"]
            self.assertEqual((proxy["type"], proxy["httpMethod"]), ("aws_proxy", "POST"))
            self.assertIn("${" + name + ".Arn}", proxy["uri"]["Fn::Sub"])
            target = "arn:${AWS::Partition}:execute-api:${AWS::Region}:${AWS::AccountId}:${Api}/pilot/"
            self.assertEqual(permissions[name + "Invoke"], {
                "Action": "lambda:InvokeFunction", "FunctionName": ref(name),
                "Principal": "apigateway.amazonaws.com", "SourceAccount": ref("AWS::AccountId"),
                "SourceArn": sub(target + method.upper() + path.replace("{evidence}", "*"))})
