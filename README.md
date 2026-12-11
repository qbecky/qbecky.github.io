# Personal Website

The code for my static personal website. Project and Publication data is read from a .json file by a Python script, which generates additional pages of the website. Javascript on the page also reads from the .json file and generates a dynamically laid out grid based on a recursive algorithm.

## Development

Gulp will auto-recompile and build the code for easy development. 

The main gulp command is `gulp dev` which starts an http server. When python or sass files are changed, they are recompiled. Note that you may need to run `npm install` the first time you run the gulp command.

Running `gulp build` will build python and sass files.

(Building the python files also updates the date at the bottom of the page.)

`homeStylesheet.css` and `projectGridStylesheet.css` in `website/public/css/` are compiled from the `.scss` files in `website/src/sass/`. Edit the `.scss` files, not the compiled `.css`: `gulp sass` and `gulp build` overwrite the `.css`. The two font stylesheets are generated too (see [Fonts](#fonts)). The other stylesheets in `website/public/css/` have no source file and are edited directly.

In a terminal, install `gulp` and `sass` through the `brew` commands

```
brew install gulp
brew install sass/sass/sass
```

## Building Python files

You will need to install a few libraries to run the script `build.sh`, you can run

```
conda create --name web_env
conda activate web_env
conda install -y pillow absl-py
pip install pybtex setuptools
```

## Deployment

In order to deploy through github pages, a new branch with the `website` subdirectory as its root must be created to do this, run the command

```
git subtree push --prefix website  origin gh-pages
```

If the `subtree push` fails mysteriously, try deleting the local & remote `gh-pages` branch with 
```
git push -d origin gh-pages
git branch -d gh-pages
``` 
and then run the above command again. [This is probably not the best way to fix this...]

## Adding a paper

In order to add a paper from a list of publications, you must:
- Add an entry to `data/paper_data.json` following the existing entries. The paths must be given relative to the position of `index.html` or `paper_pages/` depending on the field.
- Add the associated material in a new folder in `papers/` with the same name as the one given in `data/paper_data.json` in the field `"project_name"`.
- Optionally add page-specific material to that folder: `extra_content.html` holds sections placed between the abstract and the citation (3D viewers, videos, ...), and `extra_head.html` holds tags added at the end of `<head>` (an importmap, a script, ...). Paths inside these files are relative to `paper_pages/`.
- Run `public/src/py/static_page_generator.py` with the conda environment activated `conda activate web_env`. Be careful with the flag `--erase existing` and specify the list of project pages you would like to update.
- Do not edit the pages in `paper_pages/` by hand: `--erase_existing` regenerates them from the template and the paper's folder, and anything written directly in a page is lost.
- Run `website/src/py/static_list_generator.py` to add the paper to the lists of `index.html` and `publications.html` (see below).

## Publication, teaching and miscellanea lists

The lists shown in `index.html`, `publications.html` and `miscellanea.html` are written into these pages by `website/src/py/static_list_generator.py`, from `data/paper_data.json`, `data/course_data.json` and `data/miscellanea_data.json`. After editing one of these data files, run

```
cd website/src/py
python3 static_list_generator.py
```

(`build.sh` and `gulp build` also run it, and `gulp dev` reruns it when a data file changes.) A change in a data file does not appear on the website until the script has run. The script only rewrites what is between the `<!-- ...-list: generated ... -->` and `<!-- end of ...-list -->` comments of each page; do not edit that part by hand.

## Fonts

The original font files are in `website/src/fonts/`. The pages do not load them: `website/src/py/font_subsetter.py` writes two smaller files per font to `website/public/img/fonts/`

- `<name>-latin.woff2`, with only the characters of the languages written in the Latin alphabet, which is the file visitors download,
- `<name>-full.woff2`, the complete font, which a browser downloads only if a page shows another character (Greek, Cyrillic, a mathematical symbol, ...),

and it writes `linuxFontsStylesheet.css` and `jetbrainsFontsStylesheet.css` in `website/public/css/`. Do not edit these two stylesheets or the files in `website/public/img/fonts/` by hand.

To add a font or a weight, add the original file to `website/src/fonts/`, declare it in `FONT_FACES` at the top of the script, then run

```
pip install fonttools brotli
cd website/src/py
python3 font_subsetter.py
```

The script is not part of `build.sh` or `gulp build`: it only needs to run when the fonts or the constants at the top of the script change.

## Adding a page

To add a page, you must:
- Add the page to the list of pages to be updated when running the `public/src/py/update_date.py` script.
