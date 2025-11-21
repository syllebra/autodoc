# 📄 Python Source-to-PDF Documentation Generator

This project provides a command-line tool that automatically generates a
**styled, feature-rich PDF documentation file** from a directory of
Python source files.\
It scans modules, classes, functions, signatures, and docstrings---and
formats everything into a clean PDF with:

-   Cover page\
-   Table of Contents\
-   Syntax-highlighted signatures\
-   Parameter tables\
-   Parsed docstrings\
-   Automatic bookmarks & PDF outline\
-   Per-module sections

Perfect for shipping documentation with your project or producing
developer-friendly reference material.

------------------------------------------------------------------------

## ✨ Features

-   🔍 **Recursive source directory scan**\
-   📘 **Beautiful PDF layout** using ReportLab\
-   🧭 **Automatic table of contents** + PDF bookmarks\
-   🧩 **Class and function signatures with syntax highlighting**\
-   📑 **Supports Google-style, NumPy-style, and other parsed
    docstrings**\
-   🎨 **Theme-based styling system**\
-   🚫 **Exclude directories** (e.g., `venv`, `.git`, `__pycache__`)

------------------------------------------------------------------------

## 📦 Installation

Clone the repository and install dependencies:

``` bash
pip install -r requirements.txt
```

Required main packages:

-   `reportlab`
-   `docstring_parser`

------------------------------------------------------------------------

## ▶️ Usage

``` bash
python generate_pdf.py <source_dir> [options]
```

### **Arguments**

  -----------------------------------------------------------------------
  Option                      Description
  --------------------------- -------------------------------------------
  `source`                    Directory containing Python source files
                              (default: current directory).

  `-o`, `--output`            Output PDF filename.

  `-t`, `--title`             Project title displayed on cover page.

  `-a`, `--author`            Author name for cover page.

  `-v`, `--version`           Version string (e.g., `1.0.0`).

  `-x`, `--exclude`           Directories to exclude (default: venv,
                              .git, etc.).
  -----------------------------------------------------------------------

### **Example**

``` bash
python generate_pdf.py src/   --output Documentation.pdf   --title "My Project Docs"   --author "John Doe"   --version "2.0.1"
```

------------------------------------------------------------------------

## 📁 Output

The generated PDF includes:

-   Cover page with title, date, author, version\
-   Automatically generated Table of Contents\
-   Module sections\
-   Class definitions with docstrings\
-   Function/method signatures\
-   Fully parsed docstring content (parameters, returns, descriptions)

------------------------------------------------------------------------

## 🛠️ How It Works

The script:

1.  Parses `.py` files using `ast`
2.  Extracts docstrings via `docstring_parser`
3.  Converts data into ReportLab flowables
4.  Builds a multi-page PDF with bookmarks and styled content

------------------------------------------------------------------------

## 📝 License

You may place your project's license here (MIT, Apache-2.0, etc.).
