"""
Huffman File Compressor - interface graphique (Tkinter)

Ce fichier ne contient AUCUN algorithme de compression.
Il se contente de :
  1. laisser l'utilisateur choisir un fichier,
  2. lancer le programme C avec :   compresseurHuff.exe c <entree> <sortie>   (compresser)
                                    compresseurHuff.exe d <entree> <sortie>   (decompresser)
  3. afficher le resultat et les tailles des fichiers.

Tout le travail de Huffman est fait par compresseurHuff.exe (compile depuis compresseurHuff.c).
"""

import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

# --------------------------------------------------------------------------
# Reglages generaux
# --------------------------------------------------------------------------

APP_TITLE = "Huffman File Compressor"

# Nom du programme C compile. Si vous le renommez, changez-le ICI uniquement.
EXE_NAME = "compresseurHuff.exe"
SOURCE_NAME = "compresseurHuff.c"

# Dossier qui contient interface.py : compresseurHuff.exe doit se trouver au meme endroit.
BASE_DIR = Path(__file__).resolve().parent

# Palette de couleurs (sobre, avec une seule couleur d'accent par action)
BG = "#F3F5F9"          # fond de la fenetre
CARD = "#FFFFFF"        # fond des cartes
BORDER = "#DCE1EB"      # fines bordures
HEADER_BG = "#1C2740"   # bandeau du haut
HEADER_FG = "#FFFFFF"
HEADER_SUB = "#AEB8D0"
TEXT = "#1B2236"
MUTED = "#6A7491"
BLUE = "#2456D3"
BLUE_HOVER = "#1B45B0"
TEAL = "#0E8A78"
TEAL_HOVER = "#0A6F60"
GRAY_BTN = "#E6EAF2"
GRAY_HOVER = "#D5DBE8"
DISABLED_BG = "#E4E8F0"
DISABLED_FG = "#9AA3B8"
OK_COLOR = "#0E8A78"
ERR_COLOR = "#C23B3B"

PLACEHOLDER = "No file selected"

FONT_FAMILY = "Segoe UI"  # police de Windows ; Tkinter choisit une autre si absente
F_TITLE = (FONT_FAMILY, 20, "bold")
F_BODY = (FONT_FAMILY, 10)
F_BODY_BOLD = (FONT_FAMILY, 10, "bold")
F_SMALL = (FONT_FAMILY, 9)
F_BTN = (FONT_FAMILY, 10, "bold")
F_STATUS = (FONT_FAMILY, 13, "bold")
F_VALUE = (FONT_FAMILY, 16, "bold")


# --------------------------------------------------------------------------
# Partie "logique" : aucune interface ici, seulement subprocess
# --------------------------------------------------------------------------

def find_executable():
    """Cherche compresseurHuff.exe a cote de interface.py. Renvoie un Path ou None.
    (huff.exe et les noms sans .exe sont acceptes en secours, pour les tests.)"""
    for name in (EXE_NAME, "compresseurHuff", "huff.exe", "huff"):
        candidate = BASE_DIR / name
        if candidate.is_file():
            return candidate
    return None


def output_path_for(mode, source):
    """Choisit ou creer le fichier resultat : dans le MEME dossier que le
    fichier choisi.

      Compression    : test.txt      ->  test.txt.huf
      Decompression  : test.txt.huf  ->  test_restored.txt
                       (l'extension d'origine est conservee, donc le
                        fichier restaure s'ouvre normalement par double-clic)
    """
    if mode == "c":
        return source.with_name(source.name + ".huf")

    if source.suffix.lower() == ".huf":
        original = Path(source.stem)          # "test.txt"
        return source.with_name(f"{original.stem}_restored{original.suffix}")
    return source.with_name(source.name + "_restored")


def friendly_error(raw):
    """Traduit les messages techniques du programme C en phrases claires."""
    low = raw.lower()
    if "is not a compressed file" in low:
        return ("This file is not a valid .huf file. "
                "Choose a file that was created by this compressor.")
    if "header is damaged" in low:
        return "The .huf file is damaged (its header cannot be read)."
    if "file ends too early" in low:
        return "The .huf file is incomplete or corrupted."
    if "cannot create" in low:
        return ("The output file could not be created. "
                "Check that the folder is writable.")
    if "cannot open" in low:
        return ("The program could not open the input file. "
                "If the path contains accents or special characters, "
                "move the file to a simpler location.")
    return raw or "The program failed without giving a reason."


def run_huff(exe, mode, source, destination):
    """Lance compresseurHuff.exe avec subprocess.run() et une LISTE d'arguments.

    Une liste (et pas une phrase) veut dire que chaque element est transmis
    tel quel : les espaces dans les chemins ne posent aucun probleme et
    rien n'est interprete par un shell.

    Renvoie un dictionnaire : {"ok": bool, "error": str, "output": str}
    """
    command = [str(exe), mode, str(source), str(destination)]

    options = {}
    if os.name == "nt":
        # Evite qu'une fenetre noire clignote a chaque lancement
        options["creationflags"] = subprocess.CREATE_NO_WINDOW

    try:
        completed = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            capture_output=True,      # recupere ce que le programme C affiche
            text=True,
            errors="replace",
            **options,
        )
    except FileNotFoundError:
        return {"ok": False, "output": "",
                "error": f"The program was not found: {exe}"}
    except PermissionError:
        return {"ok": False, "output": "",
                "error": f"Windows refused to run {Path(exe).name} "
                         "(permission denied or blocked by antivirus)."}
    except OSError as exc:
        return {"ok": False, "output": "",
                "error": f"The program could not be started: {exc}"}

    output = completed.stdout.strip()
    errors = completed.stderr.strip()

    if completed.returncode != 0:
        # Le programme C peut laisser un fichier a moitie ecrit : on le supprime
        try:
            if Path(destination).exists():
                Path(destination).unlink()
        except OSError:
            pass
        message = friendly_error(errors)
        if not errors:
            message = f"The program stopped with error code {completed.returncode}."
        return {"ok": False, "output": output, "error": message}

    if not Path(destination).is_file():
        return {"ok": False, "output": output,
                "error": "The program finished but no output file was created."}

    return {"ok": True, "output": output, "error": ""}


def human_size(n):
    """12345 -> '12.1 KB'"""
    if n < 1024:
        return f"{n} B"
    value = float(n)
    for unit in ("KB", "MB", "GB"):
        value /= 1024
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}"


# --------------------------------------------------------------------------
# Partie "interface"
# --------------------------------------------------------------------------

class FlatButton(tk.Button):
    """Bouton plat colore, avec changement de couleur au survol."""

    def __init__(self, master, text, command, bg, hover, fg="#FFFFFF", **kw):
        super().__init__(
            master, text=text, command=command, bg=bg, fg=fg,
            activebackground=hover, activeforeground=fg,
            disabledforeground=DISABLED_FG,
            relief="flat", bd=0, padx=22, pady=9, cursor="hand2",
            font=F_BTN, **kw)
        self._bg, self._hover, self._enabled = bg, hover, True
        self.bind("<Enter>", lambda e: self._enabled and self.configure(bg=self._hover))
        self.bind("<Leave>", lambda e: self._enabled and self.configure(bg=self._bg))

    def set_enabled(self, enabled):
        self._enabled = enabled
        if enabled:
            self.configure(state="normal", bg=self._bg, cursor="hand2")
        else:
            self.configure(state="disabled", bg=DISABLED_BG, cursor="arrow")


class App:
    def __init__(self, root):
        self.root = root
        self.selected = None        # Path du fichier choisi (ou None)
        self.busy = False           # True pendant que le programme C travaille
        self._thread = None
        self._job = None            # infos de l'operation en cours
        self._result = None
        self._last_dir = str(Path.home())

        root.title(APP_TITLE)
        root.configure(bg=BG)
        root.minsize(620, 640)
        self._build()
        self._center(660, 700)

        if find_executable() is None:
            self._set_status(
                f"{EXE_NAME} not found",
                f"Put the compiled {EXE_NAME} in this folder:\n{BASE_DIR}",
                ERR_COLOR)

    # ---------------- construction de la fenetre ----------------

    def _card(self, parent):
        """Carte blanche avec bordure fine. Renvoie (conteneur, zone interne)."""
        outer = tk.Frame(parent, bg=BORDER)
        inner = tk.Frame(outer, bg=CARD, padx=20, pady=18)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        return outer, inner

    def _build(self):
        # --- bandeau titre + description ---
        header = tk.Frame(self.root, bg=HEADER_BG)
        header.pack(fill="x")
        tk.Label(header, text=APP_TITLE, font=F_TITLE, bg=HEADER_BG,
                 fg=HEADER_FG).pack(anchor="w", padx=28, pady=(24, 2))
        tk.Label(header,
                 text="Shrink a file with Huffman coding, or restore a .huf file "
                      "to its original content.",
                 font=F_BODY, bg=HEADER_BG, fg=HEADER_SUB,
                 wraplength=600, justify="left").pack(anchor="w", padx=28, pady=(0, 22))

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=28, pady=22)

        # --- carte 1 : choix du fichier ---
        outer, card = self._card(body)
        outer.pack(fill="x")
        tk.Label(card, text="File", font=F_BODY_BOLD, bg=CARD,
                 fg=TEXT).pack(anchor="w")
        row = tk.Frame(card, bg=CARD)
        row.pack(fill="x", pady=(8, 0))

        self.path_var = tk.StringVar(value=PLACEHOLDER)
        self.path_entry = tk.Entry(
            row, textvariable=self.path_var, state="readonly", font=F_BODY,
            readonlybackground="#F7F8FB", fg=MUTED, relief="flat",
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=BLUE)
        self.path_entry.pack(side="left", fill="x", expand=True, ipady=8,
                             padx=(0, 10))
        self.browse_btn = FlatButton(row, "Browse", self.on_browse,
                                     bg=GRAY_BTN, hover=GRAY_HOVER, fg=TEXT)
        self.browse_btn.pack(side="right")

        # --- boutons d'action ---
        actions = tk.Frame(body, bg=BG)
        actions.pack(fill="x", pady=18)
        self.compress_btn = FlatButton(actions, "Compress",
                                       lambda: self.start("c"),
                                       bg=BLUE, hover=BLUE_HOVER)
        self.compress_btn.pack(side="left", padx=(0, 10))
        self.decompress_btn = FlatButton(actions, "Decompress",
                                         lambda: self.start("d"),
                                         bg=TEAL, hover=TEAL_HOVER)
        self.decompress_btn.pack(side="left")
        self.clear_btn = FlatButton(actions, "Clear", self.on_clear,
                                    bg=GRAY_BTN, hover=GRAY_HOVER, fg=TEXT)
        self.clear_btn.pack(side="right")

        # --- carte 2 : resultat ---
        outer, card = self._card(body)
        outer.pack(fill="both", expand=True)
        tk.Label(card, text="Result", font=F_BODY_BOLD, bg=CARD,
                 fg=TEXT).pack(anchor="w")

        self.status_var = tk.StringVar()
        self.status_label = tk.Label(card, textvariable=self.status_var,
                                     font=F_STATUS, bg=CARD, anchor="w")
        self.status_label.pack(fill="x", pady=(10, 0))

        self.detail_var = tk.StringVar()
        self.detail_label = tk.Label(card, textvariable=self.detail_var,
                                     font=F_SMALL, bg=CARD, fg=MUTED,
                                     anchor="w", justify="left", wraplength=560)
        self.detail_label.pack(fill="x", pady=(4, 0))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Huff.Horizontal.TProgressbar", troughcolor=DISABLED_BG,
                        background=BLUE, bordercolor=DISABLED_BG,
                        lightcolor=BLUE, darkcolor=BLUE, thickness=6)
        self.progress = ttk.Progressbar(card, mode="indeterminate",
                                        style="Huff.Horizontal.TProgressbar")

        # trois tuiles : taille originale / taille obtenue / variation
        tiles = tk.Frame(card, bg=CARD)
        tiles.pack(fill="x", pady=(18, 0))
        self.tile_original = self._tile(tiles, "Original size")
        self.tile_output = self._tile(tiles, "Output size")
        self.tile_change = self._tile(tiles, "Change")

        self._reset_result()

    def _tile(self, parent, title):
        frame = tk.Frame(parent, bg="#F7F8FB", padx=14, pady=12,
                         highlightthickness=1, highlightbackground=BORDER)
        frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
        tk.Label(frame, text=title, font=F_SMALL, bg="#F7F8FB",
                 fg=MUTED).pack(anchor="w")
        value = tk.Label(frame, text="-", font=F_VALUE, bg="#F7F8FB", fg=TEXT)
        value.pack(anchor="w", pady=(2, 0))
        sub = tk.Label(frame, text=" ", font=F_SMALL, bg="#F7F8FB", fg=MUTED)
        sub.pack(anchor="w")
        return value, sub

    def _center(self, w, h):
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - w) // 2
        y = max(0, (self.root.winfo_screenheight() - h) // 2 - 20)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ---------------- petits utilitaires d'affichage ----------------

    def _set_status(self, title, detail="", color=TEXT):
        self.status_var.set(title)
        self.status_label.configure(fg=color)
        self.detail_var.set(detail)

    def _set_tile(self, tile, value, sub=" "):
        tile[0].configure(text=value)
        tile[1].configure(text=sub)

    def _reset_result(self):
        self._set_status("Ready", "Choose a file, then click Compress or Decompress.", MUTED)
        for tile in (self.tile_original, self.tile_output, self.tile_change):
            self._set_tile(tile, "-")

    def _set_busy(self, busy):
        self.busy = busy
        for button in (self.browse_btn, self.compress_btn,
                       self.decompress_btn, self.clear_btn):
            button.set_enabled(not busy)
        if busy:
            self.progress.pack(fill="x", pady=(12, 0), after=self.detail_label)
            self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.pack_forget()

    # ---------------- actions des boutons ----------------

    def on_browse(self):
        path = filedialog.askopenfilename(
            title="Choose a file",
            initialdir=self._last_dir,
            filetypes=[("All files", "*.*"), ("Huffman files", "*.huf")])
        if not path:                      # l'utilisateur a annule
            return
        self.selected = Path(path)
        self._last_dir = str(self.selected.parent)
        self.path_var.set(str(self.selected))
        self.path_entry.configure(fg=TEXT)
        self._reset_result()
        if self.selected.is_file():
            self._set_tile(self.tile_original,
                           human_size(self.selected.stat().st_size),
                           f"{self.selected.stat().st_size:,} bytes")

    def on_clear(self):
        if self.busy:
            return
        self.selected = None
        self.path_var.set(PLACEHOLDER)
        self.path_entry.configure(fg=MUTED)
        self._reset_result()

    def start(self, mode):
        """Verifie tout, puis lance le programme C dans un thread separe
        (pour que la fenetre ne se fige pas sur un gros fichier)."""
        if self.busy:
            return

        source = self.selected
        if source is None:
            messagebox.showwarning("No file selected",
                                   "Click Browse to choose a file first.")
            return
        if not source.is_file():
            self._set_status("File not found", str(source), ERR_COLOR)
            messagebox.showerror("File not found",
                                 f"This file no longer exists:\n{source}")
            return

        exe = find_executable()
        if exe is None:
            self._set_status(f"{EXE_NAME} not found",
                             f"Put the compiled {EXE_NAME} in this folder:\n{BASE_DIR}",
                             ERR_COLOR)
            messagebox.showerror(
                f"{EXE_NAME} not found",
                "The compression program is missing.\n\n"
                f"Compile {SOURCE_NAME} and place {EXE_NAME} in:\n{BASE_DIR}")
            return

        if mode == "c" and source.suffix.lower() == ".huf":
            messagebox.showinfo("Already compressed",
                                "This is already a .huf file. "
                                "Use Decompress to restore it.")
            return

        destination = output_path_for(mode, source)
        if destination.exists():
            if not messagebox.askyesno(
                    "Replace existing file?",
                    f"{destination.name} already exists in this folder.\n"
                    "Do you want to replace it?"):
                return

        verb = "Compressing" if mode == "c" else "Decompressing"
        self._set_status(f"{verb}...", source.name, BLUE)
        self._set_tile(self.tile_output, "-")
        self._set_tile(self.tile_change, "-")
        self._set_busy(True)

        self._job = (mode, source, destination)
        self._result = None
        self._thread = threading.Thread(
            target=self._worker, args=(exe, mode, source, destination),
            daemon=True)
        self._thread.start()
        self.root.after(100, self._poll)

    def _worker(self, exe, mode, source, destination):
        # Execute dans le thread : on ne touche PAS a l'interface ici.
        self._result = run_huff(exe, mode, source, destination)

    def _poll(self):
        # Execute dans le thread principal : verifie si le programme C a fini.
        if self._thread.is_alive():
            self.root.after(100, self._poll)
            return
        self._finish()

    def _finish(self):
        mode, source, destination = self._job
        result = self._result
        self._set_busy(False)

        if not result["ok"]:
            detail = result["error"]
            self._set_status("Operation failed", detail, ERR_COLOR)
            messagebox.showerror("Operation failed", detail)
            return

        original = source.stat().st_size
        produced = destination.stat().st_size
        self._set_tile(self.tile_original, human_size(original), f"{original:,} bytes")
        self._set_tile(self.tile_output, human_size(produced), f"{produced:,} bytes")

        if original > 0:
            change = (produced - original) / original * 100
            sign = "+" if change > 0 else ""
            self._set_tile(self.tile_change, f"{sign}{change:.1f}%",
                           "smaller" if change < 0 else
                           ("larger" if change > 0 else "same size"))
        else:
            self._set_tile(self.tile_change, "n/a", "empty file")

        title = ("File compressed successfully" if mode == "c"
                 else "File restored successfully")
        detail = f"Saved as: {destination}"
        if mode == "c" and produced >= original:
            detail += ("\nThe result is not smaller: every .huf file starts with "
                       "a fixed 1,032-byte header, so small or already "
                       "compressed files cannot shrink.")
        self._set_status(title, detail, OK_COLOR)


def main():
    # Sous Windows : evite une interface floue sur les ecrans haute resolution
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
