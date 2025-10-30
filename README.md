# make_stardict-py
Python script to make Stardict dictionary from Tab-delimited files.

Usage:

```cmd
python make_stardict.py [dictionary_txt_file] [title] (optional: --author [author] --description [description])
```

The text file must be UTF-8 encoded and formatted with each line containing one word (use "I" to separate synonyms if applicable) and its definition, separated by a tab. Use `\n` for line breaks. For example:

```
star|stars|starring|starred	a large ball of burning gas in outer space that you see as a small point of light in the sky at night\nto be one of the main actors in a play, film, etc
dictionary|dictionaries	a book that contains a list of the words in a language in the order of the alphabet and that tells you what they mean, in the same or another language
```

Links, images, and other advanced features are not currently supported.

On Windows, [KaseyJenkins/dictzip-win64: dictzip for Windows 10 (x64)](https://github.com/KaseyJenkins/dictzip-win64) can be used to compress `.dict` file.
