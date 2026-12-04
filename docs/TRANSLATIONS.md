# Translating Tone Mutant

Application translations use standard Qt Linguist catalogs. English strings in the source are the
fallback; `translations/app_es.ts` is the editable Spanish catalog. The `ToneMutant` context contains interface text and `DSPDescriptions` contains
short descriptions keyed by effect name. Source runs read the `.ts` catalog directly. The portable
build compiles a `.qm` in a temporary directory and bundles both files. Generated `.qm` files are
ignored by Git.

To update a translation, edit the `.ts` file with Qt Linguist or another Qt TS editor. Preserve
placeholders such as `{}` and markup. Add new English source strings to the appropriate context and
provide their translations. Compile the catalog using the Qt tools bundled with PySide6:

```powershell
uv run pyside6-lrelease translations/app_es.ts -qm translations/app_es.qm
```

Commit the `.ts` file only. Run the test suite; the catalog test compiles a fresh `.qm` and checks it
against the source. For a new language, copy the source catalog to `translations/app_<locale>.ts`, change its
`language` attribute, and translate its entries. Use a Qt locale code such as `fr` or `pt_BR`. The next application launch discovers the source catalog
and lists its native language name in Settings; choosing it takes effect after restart. Untranslated
entries fall back to English. The portable build bundles application catalogs and matching Qt native
dialog translations where Qt provides them.

The Persian catalog was initially machine-translated and needs review by a Persian-speaking user,
especially for MIDI and synthesizer terminology. Persian uses a right-to-left interface layout.
