#!/usr/bin/env python3
"""
face-sorter: Automatically sort images by person using face recognition.
"""

import os
import sys
import shutil
import argparse
import json
from pathlib import Path

import face_recognition
import numpy as np
from PIL import Image
from tqdm import tqdm


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff"}
ENCODINGS_FILE = "face_encodings.json"


def load_image_safe(path: Path):
    """Load image, converting to RGB if needed."""
    try:
        img = Image.open(path).convert("RGB")
        return np.array(img)
    except Exception as e:
        print(f"  [!] Could not load {path.name}: {e}")
        return None


def get_face_encodings(image_path: Path):
    """Return list of face encodings found in the image."""
    image = load_image_safe(image_path)
    if image is None:
        return []
    locations = face_recognition.face_locations(image, model="hog")
    if not locations:
        return []
    return face_recognition.face_encodings(image, locations)


def load_known_encodings(output_dir: Path):
    """Load previously saved face encodings from output directory."""
    encodings_path = output_dir / ENCODINGS_FILE
    if not encodings_path.exists():
        return {}, 0

    with open(encodings_path) as f:
        data = json.load(f)

    known = {}
    for person_id_str, enc_list in data["encodings"].items():
        known[int(person_id_str)] = [np.array(e) for e in enc_list]

    return known, data.get("next_id", len(known) + 1)


def save_known_encodings(output_dir: Path, known_encodings: dict, next_id: int):
    """Persist face encodings so incremental runs work correctly."""
    encodings_path = output_dir / ENCODINGS_FILE
    data = {
        "next_id": next_id,
        "encodings": {
            str(pid): [e.tolist() for e in encs]
            for pid, encs in known_encodings.items()
        },
    }
    with open(encodings_path, "w") as f:
        json.dump(data, f)


def match_face(encoding, known_encodings: dict, tolerance: float = 0.55):
    """Return the person_id of the best match, or None if no match."""
    best_id = None
    best_dist = tolerance

    for person_id, enc_list in known_encodings.items():
        distances = face_recognition.face_distance(enc_list, encoding)
        min_dist = float(np.min(distances))
        if min_dist < best_dist:
            best_dist = min_dist
            best_id = person_id

    return best_id


def sort_images(
    source_dir: Path,
    output_dir: Path,
    tolerance: float = 0.55,
    copy: bool = True,
    unknown_folder: bool = True,
    recursive: bool = False,
):
    """Main sorting logic."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # Discover images
    glob_fn = source_dir.rglob if recursive else source_dir.glob
    image_paths = [
        p for p in glob_fn("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    if not image_paths:
        print(f"No supported images found in {source_dir}")
        return

    print(f"Found {len(image_paths)} image(s) in {source_dir}")

    known_encodings, next_id = load_known_encodings(output_dir)
    stats = {"sorted": 0, "no_face": 0, "errors": 0}

    for img_path in tqdm(image_paths, desc="Sorting", unit="img"):
        try:
            encodings = get_face_encodings(img_path)

            if not encodings:
                if unknown_folder:
                    dest_dir = output_dir / "no_face"
                    dest_dir.mkdir(exist_ok=True)
                    _transfer(img_path, dest_dir / img_path.name, copy)
                stats["no_face"] += 1
                continue

            # Use the first (largest) face found in the image
            encoding = encodings[0]
            person_id = match_face(encoding, known_encodings, tolerance)

            if person_id is None:
                person_id = next_id
                next_id += 1
                known_encodings[person_id] = []

            # Average in the new encoding for better future matching
            known_encodings[person_id].append(encoding)

            dest_dir = output_dir / f"person_{person_id:03d}"
            dest_dir.mkdir(exist_ok=True)
            _transfer(img_path, dest_dir / img_path.name, copy)
            stats["sorted"] += 1

        except Exception as e:
            print(f"  [!] Error processing {img_path.name}: {e}")
            stats["errors"] += 1

    save_known_encodings(output_dir, known_encodings, next_id)

    print("\n── Results ────────────────────────────────")
    print(f"  Sorted into folders : {stats['sorted']}")
    print(f"  No face detected    : {stats['no_face']}")
    print(f"  Errors              : {stats['errors']}")
    print(f"  People found        : {len(known_encodings)}")
    print(f"  Output directory    : {output_dir.resolve()}")


def _transfer(src: Path, dst: Path, copy: bool):
    if copy:
        shutil.copy2(src, dst)
    else:
        shutil.move(str(src), str(dst))


def rename_person(output_dir: Path, person_id: int, name: str):
    """Rename a person_XXX folder to a real name."""
    old = output_dir / f"person_{person_id:03d}"
    new = output_dir / name
    if not old.exists():
        print(f"Folder {old} does not exist.")
        return
    old.rename(new)
    print(f"Renamed {old.name} → {new.name}")


def main():
    parser = argparse.ArgumentParser(
        description="Sort images into per-person folders using face recognition."
    )
    sub = parser.add_subparsers(dest="command")

    # sort command
    sp = sub.add_parser("sort", help="Sort images from a source directory.")
    sp.add_argument("source", help="Path to the folder containing images to sort.")
    sp.add_argument(
        "-o", "--output", default="sorted_faces",
        help="Output directory (default: ./sorted_faces)"
    )
    sp.add_argument(
        "-t", "--tolerance", type=float, default=0.55,
        help="Face match tolerance 0.0–1.0. Lower = stricter. (default: 0.55)"
    )
    sp.add_argument(
        "--move", action="store_true",
        help="Move files instead of copying them."
    )
    sp.add_argument(
        "--no-unknown", action="store_true",
        help="Do not create a no_face folder for images without detected faces."
    )
    sp.add_argument(
        "-r", "--recursive", action="store_true",
        help="Search source directory recursively."
    )

    # rename command
    rp = sub.add_parser("rename", help="Rename a person folder.")
    rp.add_argument("output", help="Output directory used during sort.")
    rp.add_argument("person_id", type=int, help="Numeric person ID to rename.")
    rp.add_argument("name", help="New name for the folder.")

    args = parser.parse_args()

    if args.command == "sort":
        sort_images(
            source_dir=Path(args.source),
            output_dir=Path(args.output),
            tolerance=args.tolerance,
            copy=not args.move,
            unknown_folder=not args.no_unknown,
            recursive=args.recursive,
        )
    elif args.command == "rename":
        rename_person(Path(args.output), args.person_id, args.name)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
