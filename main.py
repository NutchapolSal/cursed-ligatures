#!/usr/bin/env python3
"""
Create a squeezed ligature in a monospaced font.
"""

import argparse
import fontforge
import psMat
import sys
import os
import json


def create_ligature_in_font(font, target_text, target_width, char_width):
    """
    Create a squeezed ligature in an already-opened font.

    Args:
        font: An open fontforge font object
        target_text: Text to convert into a ligature (e.g., "->")
        target_width: Target width in characters (e.g., 1 for single char width)
        char_width: Width of a single character in the font

    Returns:
        True if successful, False otherwise
    """
    # Calculate total width of original glyphs
    original_glyphs = []
    total_original_width = 0

    for char in target_text:
        # Access glyph by Unicode code point for better reliability (especially with space)
        char_code = ord(char)
        if char_code not in font:
            print(f"Error: Character '{char}' (U+{char_code:04X}) not found in font")
            return False
        original_glyphs.append(char)
        total_original_width += font[char_code].width

    # Create ligature name (replace special chars for glyph naming)
    lig_name = "_".join([f"u{ord(c):04X}" for c in target_text])

    print(f"Creating ligature: {target_text} -> {lig_name}")
    print(
        f"Original width: {len(target_text)} chars, Target width: {target_width} chars"
    )

    # Create new glyph for the ligature
    if lig_name in font:
        font.removeGlyph(lig_name)

    ligature = font.createChar(-1, lig_name)

    # Calculate scale factor (will apply after combining all glyphs)
    target_total_width = char_width * target_width
    scale_x = (
        target_total_width / total_original_width if total_original_width > 0 else 1
    )

    # Combine glyphs by pasting them side-by-side
    x_offset = 0
    for char in original_glyphs:
        char_code = ord(char)
        glyph = font[char_code]

        # Copy glyph to ligature at origin
        font.selection.select(char_code)
        font.copy()
        font.selection.select(lig_name)
        font.pasteInto()

        # Translate existing ligature content left to make space for new glyph on the right
        ligature.transform(psMat.translate(-glyph.width, 0))

        # Remove anchor points to avoid conflicts
        ligature.anchorPoints = ()

        x_offset += glyph.width

    # Translate ligature back to origin
    ligature.transform(psMat.translate(x_offset, 0))

    # Now scale the entire combined ligature to target width
    ligature.transform(psMat.scale(scale_x, 1.0))

    ligature.width = int(char_width * target_width)

    # Add ligature substitution rules
    lookup_name = "custom_ligatures"
    subtable_name = f"custom_ligatures_{lig_name}"

    # Create ligature lookup if it doesn't exist
    if lookup_name not in font.gsub_lookups:
        font.addLookup(
            lookup_name, "gsub_ligature", (), (("liga", (("latn", ("dflt")),)),)
        )

    # Add subtable for this ligature
    font.addLookupSubtable(lookup_name, subtable_name)

    # Get the actual glyph names for the substitution rule
    glyph_names = tuple(font[ord(char)].glyphname for char in original_glyphs)

    # Add the substitution rule
    ligature.addPosSub(subtable_name, glyph_names)

    return True


def main():
    parser = argparse.ArgumentParser(
        description="Create squeezed ligatures in a monospaced font from JSON config"
    )
    parser.add_argument("font", help="Path to the input monospaced font file")
    parser.add_argument(
        "config",
        help="Path to JSON file containing ligature definitions [{text: string, width: number}, ...]",
    )
    parser.add_argument(
        "-o", "--output", help="Output font file path (default: <input>_ligature.<ext>)"
    )
    parser.add_argument(
        "-n", "--name", help="Output font family name (e.g., 'Consolas Ligatured')"
    )

    args = parser.parse_args()

    # Validate inputs
    if not os.path.exists(args.font):
        print(f"Error: Font file '{args.font}' not found")
        sys.exit(1)

    if not os.path.exists(args.config):
        print(f"Error: Config file '{args.config}' not found")
        sys.exit(1)

    # Load ligature definitions from JSON
    try:
        with open(args.config, "r", encoding="utf-8") as f:
            ligatures = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in config file: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: Failed to read config file: {e}")
        sys.exit(1)

    # Validate JSON structure
    if not isinstance(ligatures, list):
        print("Error: JSON must contain an array of ligature definitions")
        sys.exit(1)

    if len(ligatures) == 0:
        print("Error: JSON must contain at least one ligature definition")
        sys.exit(1)

    for i, lig in enumerate(ligatures):
        if not isinstance(lig, dict):
            print(f"Error: Ligature {i} must be an object")
            sys.exit(1)
        if "text" not in lig:
            print(f"Error: Ligature {i} missing 'text' field")
            sys.exit(1)
        if "width" not in lig:
            print(f"Error: Ligature {i} missing 'width' field")
            sys.exit(1)
        if not isinstance(lig["text"], str) or len(lig["text"]) == 0:
            print(f"Error: Ligature {i} 'text' must be a non-empty string")
            sys.exit(1)
        if not isinstance(lig["width"], (int, float)) or lig["width"] <= 0:
            print(f"Error: Ligature {i} 'width' must be a positive number")
            sys.exit(1)

    # Open the font once
    font = fontforge.open(args.font)

    # Get the width of a single character (monospaced)
    char_width = font["A"].width if "A" in font else font["a"].width

    # Process each ligature
    for i, lig_def in enumerate(ligatures):
        text = lig_def["text"]
        width = lig_def["width"]

        print(
            f"\n[{i + 1}/{len(ligatures)}] Processing ligature: {text} (width: {width})"
        )

        # Create the ligature
        success = create_ligature_in_font(font, text, width, char_width)
        if not success:
            print(f"Warning: Failed to create ligature for '{text}'")

    # Generate output filename if not provided
    output_path = args.output
    if output_path is None:
        base_name = os.path.splitext(os.path.basename(args.font))[0]
        ext = os.path.splitext(args.font)[1]
        output_path = f"{base_name}_ligature{ext}"

    # Set font name if provided
    if args.name:
        font.familyname = args.name
        font.fullname = args.name
        font.fontname = args.name.replace(" ", "")

    # Save the modified font
    print(f"\nSaving font to: {output_path}")
    font.generate(output_path)
    font.close()

    print("Done!")
    sys.exit(0)


if __name__ == "__main__":
    main()
