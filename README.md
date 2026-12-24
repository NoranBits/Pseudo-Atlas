# Pseudo Atlas

A Raven AI Company helyi, nyelvfüggetlen forráskód-értelmező modulja. **Nem fordítja futtatható kóddá és nem változtatja meg az eredetit.** A cél az AI számára tömör, visszaellenőrizhető kódmemória. Nincs szerver, fizetős modellhívás vagy külső függőség az első Python-konverterhez.

## Első működő egység

Python 3.10+ standard library parser → strukturált JSON és külön source map. Minden AST mező és sorrend megmarad, több közös op-típus mellett az eredeti AST típus is szerepel. A pontos forrás és docstring visszakereshető. A strukturális nézet nem állítja, hogy a futási vagy üzleti jelentés teljesen ismert.

```sh
python -m pseudo_atlas example.py --project example --revision working-tree
python -m unittest discover -s tests -v
```

A JSON a stdout-ra kerül, nem írja felül a forrást. Csak az explicit megadott fájlra vagy mappára dolgozik; a mappában nem követ szimbolikus linket, kihagyja az ismert generált/rejtett mappákat. Match-elhető, de még nem implementált nyelv: UNSUPPORTED. Parse hiba: PARSE_ERROR, nem rejtett siker. Ne futtass titkokat tartalmazó vagy nem engedélyezett forráson. A generált tartalom a forrás értékét megőrizheti.

## Felépítés

- `pseudo_atlas/registry.py` — verziózott konverter-nyilvántartás, nyelvfelismerés.
- `pseudo_atlas/python_converter.py` — AST-alapú normalizálás.
- `pseudo_atlas/__main__.py` — helyi parancssori belépési pont.
- `docs/CONTRACT.md` — integrációs határ, további modulok.
- `tests/` — determinisztikus regressziós próbák.

További: szabálytáblák JavaScript/C++ stb., szimbólum- és függőségi feloldás, coverage, inkrementális hash-checkpoint, file/folder/project rollup, Markdown projection, RAG import adapter. Semmilyen automatikus új converter telepítés, modell vagy remote hívás nem történik. 

Kapcsolat: [Raven AI Company](https://github.com/NoranBits/Raven-AI-Company), [konverterterv](https://github.com/NoranBits/Raven-AI-Company/blob/main/Knowledge-Builder/Deterministic-Linguistic-Converter.md).
