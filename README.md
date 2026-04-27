# 📁 face-sorter

Automatically sort photos into per-person folders using face recognition — no cloud, no API keys, runs entirely on your machine.

```
your-images/
  ├── photo1.jpg
  ├── photo2.png
  └── ...

        ↓  python sort_faces.py sort your-images/

sorted_faces/
  ├── person_001/   ← all photos of person A
  ├── person_002/   ← all photos of person B
  ├── person_003/   ← all photos of person C
  └── no_face/      ← images where no face was detected
```

---

## Requirements

| Tool | Version |
|------|---------|
| Python | 3.8 – 3.11 |
| cmake | system package |
| dlib | installed via pip |

> **macOS**: `brew install cmake`  
> **Ubuntu/Debian**: `sudo apt install cmake build-essential`  
> **Windows**: Install [CMake](https://cmake.org/download/) and Visual Studio Build Tools

---

## Installation

```bash
# 1. Clone this repo
git clone https://github.com/YOUR_USERNAME/face-sorter.git
cd face-sorter

# 2. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

> `face_recognition` installs `dlib` automatically, which compiles C++ code — this can take 2–5 minutes the first time.

---

## Usage

### Sort images from another repo / folder

```bash
python sort_faces.py sort /path/to/other-repo/images/
```

This **copies** images (original files untouched) into `./sorted_faces/` by default.

---

### Full options

```
python sort_faces.py sort <SOURCE> [OPTIONS]

Arguments:
  source                  Path to folder containing images to sort

Options:
  -o, --output DIR        Output directory (default: ./sorted_faces)
  -t, --tolerance FLOAT   Match strictness 0.0–1.0, lower = stricter (default: 0.55)
  --move                  Move files instead of copying
  --no-unknown            Skip creating a no_face/ folder
  -r, --recursive         Search source folder recursively (subfolders too)
```

### Examples

```bash
# Sort images from another repo, output to a custom folder
python sort_faces.py sort ../other-repo/photos/ -o ./my-sorted/

# Stricter matching (fewer false groupings, more folders)
python sort_faces.py sort ../other-repo/photos/ -t 0.45

# Looser matching (group more aggressively)
python sort_faces.py sort ../other-repo/photos/ -t 0.65

# Move instead of copy (faster, saves disk space)
python sort_faces.py sort ../other-repo/photos/ --move

# Recursive — include images in subfolders
python sort_faces.py sort ../other-repo/ -r
```

---

### Rename a person folder

After sorting, preview the folders and rename them to real names:

```bash
python sort_faces.py rename ./sorted_faces/ 1 "Alice"
python sort_faces.py rename ./sorted_faces/ 2 "Bob"
```

This renames `person_001/` → `Alice/`, etc.

---

## Incremental runs

The script saves a `face_encodings.json` file in the output directory. If you run it again (e.g., after adding new photos), it will **reuse existing identities** and only create new folders for new faces. Safe to run multiple times.

---

## Supported formats

`.jpg` · `.jpeg` · `.png` · `.bmp` · `.webp` · `.tiff`

---

## Tolerance guide

| Value | Behavior |
|-------|----------|
| `0.40` | Very strict — same person across different lighting may split |
| `0.55` | **Default** — good balance for most photo collections |
| `0.65` | Loose — more grouping, risk of mixing similar-looking people |

---

## Project structure

```
face-sorter/
├── sort_faces.py       ← main script
├── requirements.txt    ← Python dependencies
├── .gitignore
└── README.md
```

---

## Privacy

All processing happens **locally on your machine**. No images or face data are sent anywhere.

---

## License

MIT
