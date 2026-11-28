"""Launch Outfit Customizer from any working directory."""
from pathlib import Path
import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="Outfit Customizer by Vyom")
    parser.add_argument("--data-dir", type=Path, help="Folder for the local wardrobe database")
    args = parser.parse_args()
    try:
        from outfit_customizer.app import OutfitApp
    except ModuleNotFoundError as error:
        if error.name not in {"customtkinter", "PIL", "darkdetect", "packaging"}:
            raise
        print("Please install the app libraries first:")
        print(f'  "{sys.executable}" -m pip install -r "{Path(__file__).with_name("requirements.txt")}"')
        return 1
    app = OutfitApp(args.data_dir or Path(__file__).parent / "data")
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
