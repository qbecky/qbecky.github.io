"""This code shrinks the fonts of the website

The original font files are kept in src/fonts/ and are never sent to the visitors. For each font declared in FONT_FACES, two smaller files are written to public/img/fonts/:

	<name>-latin.woff2: the characters of the languages written in the Latin alphabet only (see LATIN_RANGES)
	<name>-full.woff2: the complete font, only compressed better than the original

and the two font stylesheets in public/css/ are rewritten so that a browser downloads the "latin" file by default, and the "full" file only if a page shows a character that is not in the "latin" file (Greek, Cyrillic, mathematical symbols, ...).
The shape and the spacing of the characters are not modified, so the pages look the same as with the original files.

In a terminal, install the two libraries needed by the script (once), then run it after adding a font or changing the constants below:

pip install fonttools brotli
python font_subsetter.py
"""

import io
import logging
import os

from fontTools import subset
from fontTools.ttLib import TTFont

def parent_dir(directory):
	return os.path.dirname(directory)

PATH_TO_SCRIPT = parent_dir(os.path.realpath(__file__))
PATH_TO_WEB = parent_dir(parent_dir(PATH_TO_SCRIPT))
PATH_TO_SOURCE_FONTS = os.path.join(PATH_TO_WEB, "src", "fonts")
PATH_TO_FONTS = os.path.join(PATH_TO_WEB, "public", "img", "fonts")
PATH_TO_CSS = os.path.join(PATH_TO_WEB, "public", "css")
# the fonts as seen from the stylesheets
FONTS_URL = "../img/fonts/"

# characters of the "latin" files, as (first, last) unicode code points
LATIN_RANGES = [
	(0x0020, 0x007E), # letters, digits and punctuation of English
	(0x00A0, 0x024F), # accented letters of the European languages
	(0x02BB, 0x02BC), (0x02C6, 0x02C6), (0x02DA, 0x02DA), (0x02DC, 0x02DC), # stand-alone accents
	(0x0300, 0x036F), # accents combined with the previous letter, which browsers also use to build an accented letter missing from the font
	(0x2000, 0x206F), # dashes, quotes, bullet, ellipsis, special spaces
	(0x20AC, 0x20AC), (0x2122, 0x2122), # euro, trademark
	(0x2190, 0x2193), # arrows
	(0x2212, 0x2212), (0x2215, 0x2215), # minus, division slash
	(0xFB00, 0xFB06), # ff, fi, fl, ... ligatures
	(0xFEFF, 0xFEFF), (0xFFFD, 0xFFFD),
]

# False: keeps the typographic features that browsers apply by default (kerning, ligatures, accents, ...)
# True: also keeps the ones a stylesheet must ask for (small capitals, old-style numerals, ...), for files about a third larger
KEEP_OPTIONAL_FEATURES = False

# stylesheet -> font faces, as (family name used in the stylesheets, original file, font-weight, font-style)
FONT_FACES = {
	"linuxFontsStylesheet.css": [
		("Linux Biolinum", "LinBiolinumO.woff", "normal", "normal"),
		("Linux Biolinum", "LinBiolinumOI.woff", "normal", "italic"),
		("Linux Biolinum", "LinBiolinumOB.woff", "bold", "normal"),
		("Linux Libertine", "LinLibertineOBI.woff", "bold", "italic"),
		("Linux Libertine", "LinLibertineOI.woff", "normal", "italic"),
		("Linux Libertine", "LinLibertineO.woff", "normal", "normal"),
		("Linux Libertine", "LinLibertineOB.woff", "bold", "normal"),
	],
	"jetbrainsFontsStylesheet.css": [
		("JetBrains", "JetBrainsMono-Regular.woff2", "normal", "normal"),
		("JetBrains", "JetBrainsMono-Italic.woff2", "normal", "italic"),
		("JetBrains", "JetBrainsMono-Bold.woff2", "bold", "normal"),
		("JetBrains", "JetBrainsMono-BoldItalic.woff2", "bold", "italic"),
		("JetBrains", "JetBrainsMono-Thin.woff2", "100", "normal"),
		("JetBrains", "JetBrainsMono-ThinItalic.woff2", "100", "italic"),
		("JetBrains", "JetBrainsMono-Light.woff2", "300", "normal"),
		("JetBrains", "JetBrainsMono-LightItalic.woff2", "300", "italic"),
	],
}

# two characters of a "full" file further apart than this are declared as two ranges in the stylesheet
MAX_GAP_IN_RANGE = 64

def is_latin(code_point):
	return any(first <= code_point <= last for first, last in LATIN_RANGES)

# control characters (tabulation, line break, ...) are in every page and are not drawn: they must not trigger a download
def is_control(code_point):
	return code_point < 0x20 or 0x7F <= code_point <= 0x9F

# returns the content of a .woff2 file with the whole original font
def compress_font(source_path):
	# the modification date of the font is kept, so that running the script again writes the same file
	font = TTFont(source_path, recalcTimestamp=False)
	font.flavor = "woff2"
	woff2_file = io.BytesIO()
	font.save(woff2_file)
	return woff2_file.getvalue()

# returns the content of a .woff2 file with the given characters of the original font
def subset_font(source_path, code_points):
	options = subset.Options()
	options.flavor = "woff2"
	# keeps the copyright and license notices of the font
	options.name_IDs = ["*"]
	options.name_languages = ["*"]
	options.notdef_outline = True
	# without the names of the glyphs, macOS draws the edges of the characters slightly differently on standard-resolution screens
	options.glyph_names = True
	# the hinting instructions are used by Windows to draw small text
	options.hinting = True
	# FontForge timestamp, not used by browsers
	options.drop_tables += ["FFTM"]
	if KEEP_OPTIONAL_FEATURES:
		options.layout_features = ["*"]
	font = subset.load_font(source_path, options)
	subsetter = subset.Subsetter(options)
	subsetter.populate(unicodes=code_points)
	subsetter.subset(font)
	woff2_file = io.BytesIO()
	subset.save_font(font, woff2_file, options)
	return woff2_file.getvalue()

# groups sorted code points into (first, last) ranges, which never contain a "latin" character
def group_in_ranges(code_points):
	ranges = []
	for code_point in code_points:
		if ranges:
			first, last = ranges[-1]
			gap = range(last + 1, code_point)
			if len(gap) <= MAX_GAP_IN_RANGE and not any(is_latin(skipped) for skipped in gap):
				ranges[-1] = (first, code_point)
				continue
		ranges.append((code_point, code_point))
	return ranges

def unicode_range(ranges):
	return ", ".join(f"U+{first:04X}" if first == last else f"U+{first:04X}-{last:04X}" for first, last in ranges)

def font_face(family, file_name, weight, style, ranges):
	return "\n".join([
		"@font-face {",
		f"    font-family: '{family}';",
		f"    src: url('{FONTS_URL}{file_name}') format('woff2');",
		f"    font-weight: {weight};",
		f"    font-style: {style};",
		"    font-display: swap;",
		f"    unicode-range: {unicode_range(ranges)};",
		"}",
	])

# writes the file if its content changed, returns whether it was written
def write_if_changed(path, content):
	mode = "b" if isinstance(content, bytes) else ""
	if os.path.exists(path):
		with open(path, "r" + mode) as existing_file:
			if existing_file.read() == content:
				return False
	with open(path, "w" + mode) as new_file:
		new_file.write(content)
	return True

def main():
	# fontTools warns about each table it does not need to subset
	logging.getLogger("fontTools").setLevel(logging.ERROR)
	for stylesheet, faces in FONT_FACES.items():
		rules = []
		for family, source_name, weight, style in faces:
			source_path = os.path.join(PATH_TO_SOURCE_FONTS, source_name)
			assert os.path.exists(source_path), f"{source_name} is missing from {PATH_TO_SOURCE_FONTS}."
			font_code_points = sorted(code_point for code_point in TTFont(source_path).getBestCmap() if not is_control(code_point))
			latin_code_points = [code_point for code_point in font_code_points if is_latin(code_point)]
			other_code_points = [code_point for code_point in font_code_points if not is_latin(code_point)]
			base_name = os.path.splitext(source_name)[0]
			# the "latin" file is the default one: its range is the same for all the fonts
			# the "full" file is only declared for the characters that are not in the "latin" file, so that the two files are never mixed for the same character
			files = [
				("latin", subset_font(source_path, latin_code_points), LATIN_RANGES, len(latin_code_points)),
				("full", compress_font(source_path), group_in_ranges(other_code_points), len(font_code_points)),
			]
			sizes = []
			for file_kind, content, ranges, character_count in files:
				if not ranges:
					continue
				file_name = f"{base_name}-{file_kind}.woff2"
				written = write_if_changed(os.path.join(PATH_TO_FONTS, file_name), content)
				rules.append(font_face(family, file_name, weight, style, ranges))
				sizes.append(f"{file_kind} {len(content) / 1024:.0f} KB ({character_count} characters{', written' if written else ''})")
			print(f"{source_name} ({os.path.getsize(source_path) / 1024:.0f} KB): {', '.join(sizes)}")
		header = f"/* Generated by website/src/py/font_subsetter.py from the fonts in website/src/fonts/: edit that script, not this file. */\n\n"
		written = write_if_changed(os.path.join(PATH_TO_CSS, stylesheet), header + "\n\n".join(rules) + "\n")
		print(f"{stylesheet}: {'updated' if written else 'already up to date'}.")

if __name__ == '__main__':
	main()
