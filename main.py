#!/usr/bin/env python3
"""
Create a squeezed ligature in a monospaced font.
"""
import argparse
import fontforge
import psMat
import sys
import os


def create_squeezed_ligature(font_path, target_text, target_width, output_path=None):
    """
    Create a new font with a squeezed ligature.
    
    Args:
        font_path: Path to the input monospaced font
        target_text: Text to convert into a ligature (e.g., "->")
        target_width: Target width in characters (e.g., 1 for single char width)
        output_path: Output font path (optional)
    """
    # Open the font
    font = fontforge.open(font_path)
    
    # Get the width of a single character (monospaced)
    char_width = font['A'].width if 'A' in font else font['a'].width
    
    # Calculate total width of original glyphs
    original_glyphs = []
    total_original_width = 0
    
    for char in target_text:
        if char not in font:
            print(f"Error: Character '{char}' not found in font")
            font.close()
            return False
        original_glyphs.append(char)
        total_original_width += font[char].width
    
    # Create ligature name (replace special chars for glyph naming)
    lig_name = "_".join([f"u{ord(c):04X}" for c in target_text])
    
    print(f"Creating ligature: {target_text} -> {lig_name}")
    print(f"Original width: {len(target_text)} chars, Target width: {target_width} chars")
    
    # Create new glyph for the ligature
    if lig_name in font:
        font.removeGlyph(lig_name)
    
    ligature = font.createChar(-1, lig_name)
    ligature.width = int(char_width * target_width)
    
    # Calculate scale factor
    target_total_width = char_width * target_width
    scale_x = target_total_width / total_original_width if total_original_width > 0 else 1
    
    # Combine glyphs
    x_offset = 0
    for char in original_glyphs:
        glyph = font[char]
        
        # Copy glyph to ligature
        font.selection.select(char)
        font.copy()
        font.selection.select(lig_name)
        font.pasteInto()
        
        # Transform: scale and translate
        transform = psMat.compose(
            psMat.scale(scale_x, 1.0),
            psMat.translate(x_offset, 0)
        )
        
        ligature.transform(transform)
        x_offset += glyph.width * scale_x
    
    # Add ligature substitution rules
    lookup_name = "custom_ligatures"
    subtable_name = "custom_ligatures_subtable"
    
    # Remove existing lookup if it exists
    try:
        font.removeLookup(lookup_name)
    except:
        pass
    
    # Create ligature lookup
    font.addLookup(
        lookup_name,
        "gsub_ligature",
        (),
        (("liga", (("latn", ("dflt")),)),)
    )
    font.addLookupSubtable(lookup_name, subtable_name)
    
    # Add the substitution rule
    ligature.addPosSub(subtable_name, tuple(original_glyphs))
    
    # Generate output filename if not provided
    if output_path is None:
        base_name = os.path.splitext(os.path.basename(font_path))[0]
        ext = os.path.splitext(font_path)[1]
        output_path = f"{base_name}_ligature{ext}"
    
    # Save the modified font
    print(f"Saving font to: {output_path}")
    font.generate(output_path)
    font.close()
    
    print("Done!")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Create a squeezed ligature in a monospaced font"
    )
    parser.add_argument(
        "font",
        help="Path to the input monospaced font file"
    )
    parser.add_argument(
        "text",
        help="Target text to convert into a ligature (e.g., '->')"
    )
    parser.add_argument(
        "width",
        type=float,
        help="Target width in characters (e.g., 1 for single character width)"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output font file path (default: <input>_ligature.<ext>)"
    )
    
    args = parser.parse_args()
    
    # Validate inputs
    if not os.path.exists(args.font):
        print(f"Error: Font file '{args.font}' not found")
        sys.exit(1)
    
    if args.width <= 0:
        print("Error: Width must be positive")
        sys.exit(1)
    
    if len(args.text) == 0:
        print("Error: Text cannot be empty")
        sys.exit(1)
    
    # Create the ligature
    success = create_squeezed_ligature(
        args.font,
        args.text,
        args.width,
        args.output
    )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()