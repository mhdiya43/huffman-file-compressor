# Huffman File Compressor

Projet universitaire : un compresseur de fichiers basé sur l'**algorithme de Huffman**.

- Toute la logique (compression et décompression) est écrite en **C**.
- Une interface graphique simple, écrite en **Python (Tkinter)**, lance le programme C.

## Fonctionnalités

- Compresser n'importe quel fichier en `.huf`
- Décompresser un fichier `.huf` pour retrouver le fichier d'origine, sans aucune perte
- Interface graphique : choix du fichier, statut, taille avant et après
- Trois modes d'utilisation du programme C : interface Python, ligne de commande, menu console

## Contenu du projet

```
huffman-file-compressor/
├── compresseurHuff.c   # programme C (algorithme de Huffman)
├── interface.py        # interface graphique Python (Tkinter)
├── test.txt            # fichier d'exemple pour tester
└── README.md
```

## Ce qu'il faut installer

- Un compilateur C : **Dev-C++** (Windows) ou `gcc`
- **Python 3** (Tkinter est inclus sous Windows). Pensez à cocher « Add python.exe to PATH » à l'installation.

## Compiler le programme C

Avec **Dev-C++** : ouvrir `compresseurHuff.c`, puis appuyer sur **F9**.
Cela crée `compresseurHuff.exe` dans le même dossier.

Ou en ligne de commande :

```
gcc compresseurHuff.c -o compresseurHuff.exe
```

## Lancer l'interface graphique

`compresseurHuff.exe` et `interface.py` doivent être dans le même dossier.

```
python interface.py
```

1. Cliquer sur **Browse** et choisir un fichier (par exemple `test.txt`).
2. Cliquer sur **Compress** : le fichier `test.txt.huf` est créé à côté.
3. Choisir `test.txt.huf`, puis cliquer sur **Decompress** : le fichier `test_restored.txt` est créé.
4. **Clear** remet l'interface à zéro.

## Utilisation en ligne de commande

```
compresseurHuff.exe c fichier_entree fichier_sortie     # compresser
compresseurHuff.exe d fichier_entree fichier_sortie     # décompresser
```

Exemple :

```
compresseurHuff.exe c test.txt test.txt.huf
compresseurHuff.exe d test.txt.huf resultat.txt
```

Sans argument, `compresseurHuff.exe` affiche un menu en mode console.

Pour vérifier que le résultat est identique à l'original (Windows) :

```
fc /b test.txt resultat.txt
```

## Comment ça marche

1. **Passe 1** : le programme compte combien de fois chaque octet apparaît.
2. Il construit l'**arbre de Huffman** : les deux nœuds les plus rares sont fusionnés, encore et encore, jusqu'à la racine.
3. Chaque octet reçoit un **code binaire** : court s'il est fréquent, long s'il est rare.
4. **Passe 2** : le programme écrit ces codes bit par bit dans le fichier `.huf`.
5. À la décompression, l'arbre est reconstruit avec les mêmes fréquences, puis les bits sont lus pour retrouver les octets.

### Format du fichier `.huf`

| Partie            | Taille      | Contenu                              |
|-------------------|-------------|--------------------------------------|
|Signature          | 4 octets    | `HUF1`                               |
| Taille originale  | 4 octets    | nombre d'octets du fichier d'origine |
| Fréquences        | 1024 octets | 256 valeurs de 4 octets              |
| Données           | variable    | les bits compressés                  |

## Limites

- L'en-tête fait toujours 1032 octets : les **petits fichiers (moins de 2 Ko environ) deviennent plus gros**.
- Les fichiers déjà compressés (zip, jpg, mp4) ne diminuent presque pas.
- Taille maximale d'un fichier : environ 4 Go.
- Les chemins avec accents ou caractères spéciaux peuvent poser problème sous Windows : utiliser un chemin simple.

## Auteurs

Projet réalisé par : 
- **Aya Oumoussa** -- **Mhdiya Elghan**
- **Othmane Laasri** -- **Mohamed Saddoun**
- Université : **Université Internationale Bleue**
