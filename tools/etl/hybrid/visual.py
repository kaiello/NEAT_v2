"""R12, R38–R41. Optional local whole-page discovery for synthetic research."""
from hashlib import sha256
from io import BytesIO
import math
import os
from pathlib import Path

from neat.core import decode, require


# LAION (MIT). Only the Transformers safetensors and paired processor snapshot.
MODEL = "laion/CLIP-ViT-B-32-laion2B-s34B-b79K"
REVISION = "1a25a446712ba5ee05982a381eed697ef9b435cf"
FILES = {
    "config.json": "1284cbff35169abb23a1c5525a8b0f543c7bd191d4b9aed63880c1571bc4191c",
    "merges.txt": "f1cd414c2d113a28b296afc0fd66ae854c0e0c34d5de373a2f5b7f62e0c02344",
    "preprocessor_config.json": "910e70b3956ac9879ebc90b22fb3bc8a75b6a0677814500101a4c072bd7857bd",
    "special_tokens_map.json": "f8c0d6c39aee3f8431078ef6646567b0aba7f2246e9c54b8b99d55c22b707cbf",
    "tokenizer.json": "b556ac8c99757ffb677208af34bc8c6721572114111a6e0aaf5fa69ff0b8d842",
    "tokenizer_config.json": "e19f34ef773563fb695f96cfcae1e4c7b112ab6ad532f6962061df5242d924f0",
    "vocab.json": "5047b556ce86ccaf6aa22b3ffccfc52d391ea4accdab9c2f2407da5b742d4363",
    "model.safetensors": "74813fbcdc750f235c9784c367ca1394d2a5c25eb0aac92761752ac239db7cff",
}


def _verified() -> dict[str, bytes]:
    location = os.environ.get("NEAT_CLIP_DIR")
    require(location)
    folder = Path(location).absolute()
    require(folder.is_dir() and not any(p.is_symlink() for p in (folder, *folder.parents)))
    require({p.name for p in folder.iterdir()} == FILES.keys())
    snapshot = {}
    for name, digest in FILES.items():
        path = folder / name
        require(not path.is_symlink() and path.is_file())
        limit = 605157884 if name == "model.safetensors" else 3_000_000
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
        require(len(raw) <= limit and sha256(raw).hexdigest() == digest)
        snapshot[name] = raw
    return snapshot


def _unit(features) -> list[float]:
    require(features.shape == (1, 512))
    vector = features[0].tolist()
    length = math.hypot(*vector)
    require(math.isfinite(length) and length > 0)
    result = [x / length for x in vector]
    require(abs(math.hypot(*result) - 1) < 1e-5)
    return result


class Visual:
    def __init__(self):
        snapshot = _verified()
        from safetensors.torch import load
        from tokenizers import Tokenizer
        from transformers import CLIPConfig, CLIPImageProcessor, CLIPModel

        # Consume the checked bytes directly. No folder discovery or Hub lookup.
        self.tokens = Tokenizer.from_buffer(snapshot["tokenizer.json"])
        self.processor = CLIPImageProcessor.from_dict(decode(snapshot["preprocessor_config.json"]))
        config = CLIPConfig.from_dict(decode(snapshot["config.json"]))
        self.model = CLIPModel.from_pretrained(
            None, config=config, state_dict=load(snapshot.pop("model.safetensors")),
            local_files_only=True,
        ).cpu().eval()

    def query(self, text: str) -> list[float]:
        import torch

        require(type(text) is str and text.strip())
        ids = self.tokens.encode(text).ids
        require(2 < len(ids) <= 77)
        with torch.inference_mode():
            return _unit(self.model.get_text_features(input_ids=torch.tensor([ids], device="cpu")))

    def page(self, png: bytes) -> list[float]:
        from PIL import Image
        import torch

        require(type(png) is bytes)
        with Image.open(BytesIO(png), formats=["PNG"]) as image:
            side = max(image.size)
            require(image.mode == "RGB" and side <= 4800 and image.width * image.height <= 16_000_000)
            # Preserve every edge through the publisher's square center crop.
            with Image.new("RGB", (side, side), "white") as square:
                square.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
                inputs = self.processor(images=square, return_tensors="pt")
        with torch.inference_mode():
            return _unit(self.model.get_image_features(**inputs))
