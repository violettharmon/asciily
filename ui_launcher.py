import ctypes
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

from asciily_core import DEFAULT_CHARS, RenderConfig, clean_path, play_video
from exporter import export_video

PRESETS = {
    "dense": DEFAULT_CHARS,
    "blocks": " .:-=+*#%@",
    "minimal": " .-+*#",
    "matrix": " .01|/+*#",
}

THEMES = {
    "dark": {
        "bg": "#0e0e0e",           # глубокий графитовый фон окна
        "card": "#181818",         # карточки секций
        "card_alt": "#262626",     # вторичные кнопки, ховеры, активная вкладка
        "field": "#121212",        # поля ввода
        "border": "#3a3a3a",       # рамка карточек и полей
        "border_focus": "#d4d4d4", # фокус поля ввода
        "fg": "#f5f5f5",           # основной текст
        "muted": "#a3a3a3",        # подписи и описания
        "accent": "#4E4E4E",       # главная кнопка и прогресс (в паре с тёмным текстом в UI)
        "accent_hover": "#ffffff",
        "trough": "#303030",       # дорожка слайдеров и шкалы прогресса
        "dwm_dark": 1,
    },
    "light": {
        "bg": "#e8e8e8",           # плотный светло-серый фон
        "card": "#ffffff",         # чистые карточки секций
        "card_alt": "#ededed",     # вторичные кнопки и пресеты
        "field": "#f6f6f6",        # поля ввода
        "border": "#bdbdbd",       # рамка карточек и полей
        "border_focus": "#262626", # фокус поля ввода
        "fg": "#111111",           # контрастный текст
        "muted": "#595959",        # описания и подписи
        "accent": "#8F8F8F",       # главная кнопка и прогресс
        "accent_hover": "#333333",
        "trough": "#cfcfcf",       # дорожка слайдеров и шкалы прогресса
        "dwm_dark": 0,
    },
}

I18N = {
    "ru": {
        "browse": "Обзор",
        "file_placeholder": "Выберите видеофайл...",
        "tab_basic": "Основные",
        "tab_advanced": "Расширенные",
        "sec_render": "Параметры рендера",
        "sec_chars": "Символы и звук",
        "sec_geometry": "Геометрия и размытие",
        "sec_export": "Экспорт видео",
        "cols": "Колонки",
        "cols_help": "Ширина сетки в символах. Больше значение — выше детализация, но ниже FPS.",
        "glow": "Свечение",
        "glow_help": "Интенсивность ореола и подсветки ярких участков (0.0–2.0).",
        "threshold": "Порог фона",
        "threshold_help": "Отсекает тёмный фон, чтобы силуэт оставался чистым (0–255).",
        "preset": "Пресет символов",
        "preset_help": "Быстрый выбор набора от редких символов к плотным.",
        "preset_dense": "Плотный ASCII",
        "preset_blocks": "Блоки",
        "preset_minimal": "Минимум",
        "preset_matrix": "Матрица",
        "chars": "Набор символов",
        "chars_help": "Любые символы от светлых/редких к тёмным/плотным.",
        "audio": "Звук при воспроизведении",
        "audio_help": "Синхронизирует кадры с аудиодорожкой через ffmpeg и pygame.",
        "loop": "Зацикливать видео",
        "loop_help": "Автоматически перезапускает воспроизведение по окончании.",
        "aspect": "Масштаб строк",
        "aspect_help": "Компенсация высоты символов (обычно 0.45–0.65).",
        "blur": "Сила блюра (Sigma)",
        "blur_help": "Радиус мягкого свечения по сетке яркости.",
        "cell_size": "Размер клетки (Ш × В)",
        "cell_size_help": "Размер одного спрайта в пикселях при рендере.",
        "export_format": "Формат файла",
        "export_format_help": "MP4 (H.264 + AAC) для совместимости или WEBM (VP9 + Opus).",
        "keep_audio": "Сохранять звук при экспорте",
        "keep_audio_help": "Подмешивает оригинальную аудиодорожку через ffmpeg.",
        "play": "Запустить",
        "export": "Экспорт",
        "cancel": "Отмена",
        "ready": "Готово",
        "playing": "Воспроизведение...",
        "exporting": "Экспорт: {done}/{total}",
        "cancelling": "Отмена...",
        "err_file": "Выберите существующий видеофайл.",
        "err_num": "Проверьте корректность числовых полей.",
        "saved": "Сохранено: {path}",
        "theme_lbl": "Тема",
        "lang_lbl": "Язык",
        "theme_dark": "Тёмная",
        "theme_light": "Светлая",
        "reset": "Сбросить",
        "reset_help": "Вернуть параметры к значениям по умолчанию"
    },
    "en": {
        "browse": "Browse",
        "file_placeholder": "Select a video file...",
        "tab_basic": "Basic",
        "tab_advanced": "Advanced",
        "sec_render": "Render Settings",
        "sec_chars": "Characters & Audio",
        "sec_geometry": "Geometry & Blur",
        "sec_export": "Video Export",
        "cols": "Columns",
        "cols_help": "Grid width in characters. Higher means more detail, lower FPS.",
        "glow": "Glow",
        "glow_help": "Bloom and highlight boost on bright areas (0.0–2.0).",
        "threshold": "Threshold",
        "threshold_help": "Cuts out dark background to keep silhouettes clean (0–255).",
        "preset": "Charset Preset",
        "preset_help": "Quick switch between sparse and dense character ramps.",
        "preset_dense": "Dense ASCII",
        "preset_blocks": "Blocks",
        "preset_minimal": "Minimal",
        "preset_matrix": "Matrix",
        "chars": "Characters",
        "chars_help": "Any characters ordered from light/sparse to heavy/dense.",
        "audio": "Audio playback",
        "audio_help": "Syncs frames to audio track via ffmpeg and pygame.",
        "loop": "Loop video",
        "loop_help": "Restarts playback automatically at the end.",
        "aspect": "Aspect Scale",
        "aspect_help": "Row height compensation factor (typically 0.45–0.65).",
        "blur": "Blur Sigma",
        "blur_help": "Gaussian blur radius on the luminance grid.",
        "cell_size": "Cell Size (W × H)",
        "cell_size_help": "Sprite tile dimensions in pixels during rendering.",
        "export_format": "Export Format",
        "export_format_help": "MP4 (H.264 + AAC) for compatibility or WEBM (VP9 + Opus).",
        "keep_audio": "Mux source audio on export",
        "keep_audio_help": "Copies original audio track using ffmpeg.",
        "play": "Play Live",
        "export": "Export Video",
        "cancel": "Cancel",
        "ready": "Ready",
        "playing": "Playing...",
        "exporting": "Exporting: {done}/{total}",
        "cancelling": "Cancelling...",
        "err_file": "Choose a valid video file.",
        "err_num": "Check that all numeric fields are valid.",
        "saved": "Saved: {path}",
        "theme_lbl": "Theme",
        "lang_lbl": "Language",
        "theme_dark": "Dark",
        "theme_light": "Light",
        "reset": "Reset",
        "reset_help": "Restore default settings",
    },
}

def resource_path(rel_path: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)


def apply_app_icon(root: tk.Tk) -> None:
    ico = resource_path("assets/asciily.ico")
    if os.name == "nt" and os.path.isfile(ico):
        try:
            root.iconbitmap(default=ico)
            root.wm_iconbitmap(ico)
            return
        except tk.TclError:
            pass

    png = resource_path("assets/logo.png")
    if os.path.isfile(png):
        try:
            img = tk.PhotoImage(file=png)
            root.iconphoto(True, img)
            root._icon_img = img
        except tk.TclError:
            pass


class CollapsibleCard(tk.Frame):
    def __init__(self, parent: tk.Widget, title: str, theme: dict, expanded: bool = True) -> None:
        super().__init__(parent, highlightthickness=1, bd=0)
        self.expanded = expanded
        self.theme = theme

        self.header = tk.Frame(self, cursor="hand2")
        self.header.pack(fill="x", padx=14, pady=(12, 8))

        self.title_lbl = tk.Label(self.header, text=title, font=("Segoe UI", 10, "bold"))
        self.title_lbl.pack(side="left")

        self.arrow_lbl = tk.Label(self.header, text="⌃" if expanded else "⌄", font=("Segoe UI", 10))
        self.arrow_lbl.pack(side="right")

        self.body = tk.Frame(self)
        if expanded:
            self.body.pack(fill="x", padx=14, pady=(0, 14))

        for w in (self.header, self.title_lbl, self.arrow_lbl):
            w.bind("<Button-1>", self._toggle)

    def _toggle(self, _event=None) -> None:
        self.expanded = not self.expanded
        self.arrow_lbl.config(text="⌃" if self.expanded else "⌄")
        if self.expanded:
            self.body.pack(fill="x", padx=14, pady=(0, 14))
        else:
            self.body.pack_forget()

    def set_title(self, title: str) -> None:
        self.title_lbl.config(text=title)

    def apply_theme(self, theme: dict) -> None:
        self.theme = theme
        self.config(bg=theme["card"], highlightbackground=theme["border"])
        self.header.config(bg=theme["card"])
        self.body.config(bg=theme["card"])
        self.title_lbl.config(bg=theme["card"], fg=theme["fg"])
        self.arrow_lbl.config(bg=theme["card"], fg=theme["muted"])


class AsciilyApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("asciily")
        self.root.geometry("680x720")
        self.root.minsize(580, 560)
        apply_app_icon(self.root)
        

        self.lang = "en"
        self.theme_name = "dark"
        self.active_tab = "basic"
        self.cancel_flag = False
        self.worker: threading.Thread | None = None
        self._syncing = False

        self.cards: list[CollapsibleCard] = []
        self.themed_frames: list[tk.Frame] = []
        self.themed_labels: list[tuple[tk.Label, str]] = []
        self.themed_entries: list[tk.Entry] = []
        self.themed_checks: list[tk.Checkbutton] = []
        self.themed_scales: list[tk.Scale] = []
        self.i18n_widgets: list[tuple[tk.Widget, str]] = []

        self.input_var = tk.StringVar()
        self.cols_var = tk.StringVar(value="200")
        self.glow_var = tk.StringVar(value="0.95")
        self.threshold_var = tk.StringVar(value="10.0")
        self.chars_var = tk.StringVar(value=DEFAULT_CHARS)
        self.preset_key = "dense"
        self.audio_var = tk.BooleanVar(value=True)
        self.loop_var = tk.BooleanVar(value=True)
        self.aspect_var = tk.StringVar(value="0.52")
        self.blur_var = tk.StringVar(value="1.6")
        self.cell_w_var = tk.StringVar(value="6")
        self.cell_h_var = tk.StringVar(value="10")
        self.format_var = tk.StringVar(value="mp4")
        self.keep_audio_var = tk.BooleanVar(value=True)
        self.status_key = "ready"
        self.status_extra = ""

        self._build_layout()
        self._bind_sync()
        self._apply_language()
        self._apply_theme()

    def _t(self, key: str) -> str:
        return I18N[self.lang][key]

    def _theme(self) -> dict:
        return THEMES[self.theme_name]

    def _build_layout(self) -> None:
        top = tk.Frame(self.root)
        top.pack(fill="x", padx=20, pady=(16, 10))
        self.themed_frames.append(top)

        brand = tk.Label(top, text="asciily", font=("Segoe UI", 18, "bold"))
        brand.pack(side="left")
        self.themed_labels.append((brand, "fg"))

        controls = tk.Frame(top)
        controls.pack(side="right")
        self.themed_frames.append(controls)

        self.theme_btn = tk.Button(controls, relief="flat", bd=0, padx=10, pady=4, cursor="hand2", command=self._toggle_theme)
        self.theme_btn.pack(side="left", padx=(0, 6))

        self.lang_btn = tk.Button(controls, relief="flat", bd=0, padx=10, pady=4, cursor="hand2", command=self._toggle_lang)
        self.lang_btn.pack(side="left")

        file_card = tk.Frame(self.root, highlightthickness=1, bd=0)
        file_card.pack(fill="x", padx=20, pady=(0, 12))
        self.cards.append(file_card)  # type: ignore[arg-type]

        file_inner = tk.Frame(file_card)
        file_inner.pack(fill="x", padx=12, pady=10)
        self.themed_frames.append(file_inner)

        self.file_entry = self._make_entry(file_inner, self.input_var)
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 8), ipady=5)

        self.browse_btn = tk.Button(file_inner, relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=self._pick_input)
        self.browse_btn.pack(side="left")
        self.i18n_widgets.append((self.browse_btn, "browse"))

        nav = tk.Frame(self.root)
        nav.pack(fill="x", padx=20, pady=(0, 10))
        self.themed_frames.append(nav)

        self.basic_tab_btn = tk.Button(nav, relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=lambda: self._switch_tab("basic"))
        self.basic_tab_btn.pack(side="left", padx=(0, 6))
        self.i18n_widgets.append((self.basic_tab_btn, "tab_basic"))

        self.adv_tab_btn = tk.Button(nav, relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=lambda: self._switch_tab("advanced"))
        self.adv_tab_btn.pack(side="left")
        self.i18n_widgets.append((self.adv_tab_btn, "tab_advanced"))

        scroll_wrap = tk.Frame(self.root)
        scroll_wrap.pack(fill="both", expand=True, padx=20)
        self.themed_frames.append(scroll_wrap)

        self.canvas = tk.Canvas(scroll_wrap, highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(scroll_wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scroll_content = tk.Frame(self.canvas)
        self.themed_frames.append(self.scroll_content)
        self.canvas_win = self.canvas.create_window((0, 0), window=self.scroll_content, anchor="nw")

        self.scroll_content.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_win, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.basic_container = tk.Frame(self.scroll_content)
        self.adv_container = tk.Frame(self.scroll_content)
        self.themed_frames.extend([self.basic_container, self.adv_container])

        self._build_basic_sections()
        self._build_advanced_sections()

        footer = tk.Frame(self.root)
        footer.pack(fill="x", padx=20, pady=(10, 16))
        self.themed_frames.append(footer)

        prog_bg = tk.Frame(footer, height=6)
        prog_bg.pack(fill="x", pady=(0, 6))
        self.prog_bg = prog_bg
        self.prog_fill = tk.Frame(prog_bg, height=6, width=0)
        self.prog_fill.place(x=0, y=0, relheight=1.0)
        

        status_row = tk.Frame(footer)
        status_row.pack(fill="x", pady=(0, 10))
        self.themed_frames.append(status_row)

        self.status_lbl = tk.Label(status_row, font=("Segoe UI", 9))
        self.status_lbl.pack(side="left")
        self.themed_labels.append((self.status_lbl, "muted"))

        self.pct_lbl = tk.Label(status_row, text="0%", font=("Segoe UI", 9))
        self.pct_lbl.pack(side="right")
        self.themed_labels.append((self.pct_lbl, "muted"))

        btns = tk.Frame(footer)
        btns.pack(fill="x")
        self.themed_frames.append(btns)

        self.play_btn = tk.Button(btns, relief="flat", bd=0, padx=18, pady=9, font=("Segoe UI", 10, "bold"), cursor="hand2", command=self._start_play)
        self.play_btn.pack(side="left", padx=(0, 8))
        self.i18n_widgets.append((self.play_btn, "play"))

        self.export_btn = tk.Button(btns, relief="flat", bd=0, padx=16, pady=9, font=("Segoe UI", 10), cursor="hand2", command=self._start_export)
        self.export_btn.pack(side="left")
        self.i18n_widgets.append((self.export_btn, "export"))

        self.cancel_btn = tk.Button(btns, relief="flat", bd=0, padx=14, pady=9, font=("Segoe UI", 10), state="disabled", command=self._cancel_export)
        self.cancel_btn.pack(side="right")
        self.i18n_widgets.append((self.cancel_btn, "cancel"))

        self.reset_btn = tk.Button(btns, relief="flat", bd=0, padx=14, pady=9, font=("Segoe UI", 10), cursor="hand2", command=self._reset_defaults)
        self.reset_btn.pack(side="right", padx=(0, 8))
        self.i18n_widgets.append((self.reset_btn, "reset"))

        self._switch_tab("basic")

    def _make_entry(self, parent: tk.Widget, var: tk.StringVar, width: int | None = None) -> tk.Entry:
        kwargs = {"textvariable": var, "relief": "flat", "highlightthickness": 1, "bd": 0, "font": ("Segoe UI", 10)}
        if width is not None:
            kwargs["width"] = width
        entry = tk.Entry(parent, **kwargs)
        self.themed_entries.append(entry)
        return entry

    def _add_slider_field(
        self,
        parent: tk.Frame,
        label_key: str,
        help_key: str,
        var: tk.StringVar,
        from_: float,
        to: float,
        resolution: float,
    ) -> None:
        row = tk.Frame(parent)
        row.pack(fill="x", pady=(0, 12))
        self.themed_frames.append(row)

        top = tk.Frame(row)
        top.pack(fill="x")
        self.themed_frames.append(top)

        lbl = tk.Label(top, font=("Segoe UI", 9, "bold"))
        lbl.pack(side="left")
        self.themed_labels.append((lbl, "fg"))
        self.i18n_widgets.append((lbl, label_key))

        entry = self._make_entry(top, var, width=9)
        entry.pack(side="right", ipady=3)

        scale = tk.Scale(
            row,
            from_=from_,
            to=to,
            resolution=resolution,
            orient="horizontal",
            showvalue=False,
            highlightthickness=0,
            bd=0,
            sliderrelief="flat",
        )
        scale.set(float(var.get()))
        scale.pack(fill="x", pady=(4, 2))
        self.themed_scales.append(scale)

        def on_scale(val: str) -> None:
            if self._syncing:
                return
            self._syncing = True
            try:
                if resolution >= 1:
                    var.set(str(int(float(val))))
                else:
                    var.set(f"{float(val):.2f}".rstrip("0").rstrip("."))
            finally:
                self._syncing = False

        def on_entry(*_args) -> None:
            if self._syncing:
                return
            self._syncing = True
            try:
                num = float(var.get().replace(",", "."))
                clamped = max(from_, min(to, num))
                scale.set(clamped)
            except ValueError:
                pass
            finally:
                self._syncing = False

        scale.configure(command=on_scale)
        var.trace_add("write", on_entry)

        help_lbl = tk.Label(row, font=("Segoe UI", 8), wraplength=580, justify="left")
        help_lbl.pack(anchor="w")
        self.themed_labels.append((help_lbl, "muted"))
        self.i18n_widgets.append((help_lbl, help_key))

    def _add_entry_field(self, parent: tk.Frame, label_key: str, help_key: str, var: tk.StringVar) -> None:
        row = tk.Frame(parent)
        row.pack(fill="x", pady=(0, 12))
        self.themed_frames.append(row)

        lbl = tk.Label(row, font=("Segoe UI", 9, "bold"))
        lbl.pack(anchor="w", pady=(0, 4))
        self.themed_labels.append((lbl, "fg"))
        self.i18n_widgets.append((lbl, label_key))

        entry = self._make_entry(row, var)
        entry.pack(fill="x", ipady=5)

        help_lbl = tk.Label(row, font=("Segoe UI", 8), wraplength=580, justify="left")
        help_lbl.pack(anchor="w", pady=(3, 0))
        self.themed_labels.append((help_lbl, "muted"))
        self.i18n_widgets.append((help_lbl, help_key))

    def _add_check_field(self, parent: tk.Frame, label_key: str, help_key: str, var: tk.BooleanVar) -> None:
        row = tk.Frame(parent)
        row.pack(fill="x", pady=(0, 10))
        self.themed_frames.append(row)

        cb = tk.Checkbutton(row, variable=var, font=("Segoe UI", 9, "bold"), relief="flat", bd=0, highlightthickness=0, cursor="hand2")
        cb.pack(anchor="w")
        self.themed_checks.append(cb)
        self.i18n_widgets.append((cb, label_key))

        help_lbl = tk.Label(row, font=("Segoe UI", 8), wraplength=580, justify="left")
        help_lbl.pack(anchor="w", padx=(22, 0))
        self.themed_labels.append((help_lbl, "muted"))
        self.i18n_widgets.append((help_lbl, help_key))

    def _build_basic_sections(self) -> None:
        render_card = CollapsibleCard(self.basic_container, "", self._theme(), expanded=True)
        render_card.pack(fill="x", pady=(0, 10))
        self.cards.append(render_card)
        self.i18n_widgets.append((render_card, "sec_render"))

        self._add_slider_field(render_card.body, "cols", "cols_help", self.cols_var, 40, 360, 1)
        self._add_slider_field(render_card.body, "glow", "glow_help", self.glow_var, 0.0, 2.0, 0.05)
        self._add_slider_field(render_card.body, "threshold", "threshold_help", self.threshold_var, 0.0, 180.0, 1.0)

        chars_card = CollapsibleCard(self.basic_container, "", self._theme(), expanded=True)
        chars_card.pack(fill="x", pady=(0, 10))
        self.cards.append(chars_card)
        self.i18n_widgets.append((chars_card, "sec_chars"))

        preset_row = tk.Frame(chars_card.body)
        preset_row.pack(fill="x", pady=(0, 10))
        self.themed_frames.append(preset_row)

        p_lbl = tk.Label(preset_row, font=("Segoe UI", 9, "bold"))
        p_lbl.pack(anchor="w", pady=(0, 4))
        self.themed_labels.append((p_lbl, "fg"))
        self.i18n_widgets.append((p_lbl, "preset"))

        preset_btns = tk.Frame(preset_row)
        preset_btns.pack(fill="x")
        self.themed_frames.append(preset_btns)

        self.preset_buttons: dict[str, tk.Button] = {}
        for key in ("dense", "blocks", "minimal", "matrix"):
            btn = tk.Button(preset_btns, relief="flat", bd=0, padx=10, pady=5, cursor="hand2", command=lambda k=key: self._select_preset(k))
            btn.pack(side="left", padx=(0, 6))
            self.preset_buttons[key] = btn
            self.i18n_widgets.append((btn, f"preset_{key}"))

        p_help = tk.Label(preset_row, font=("Segoe UI", 8))
        p_help.pack(anchor="w", pady=(3, 0))
        self.themed_labels.append((p_help, "muted"))
        self.i18n_widgets.append((p_help, "preset_help"))

        self._add_entry_field(chars_card.body, "chars", "chars_help", self.chars_var)
        self._add_check_field(chars_card.body, "audio", "audio_help", self.audio_var)
        self._add_check_field(chars_card.body, "loop", "loop_help", self.loop_var)

    def _build_advanced_sections(self) -> None:
        geom_card = CollapsibleCard(self.adv_container, "", self._theme(), expanded=True)
        geom_card.pack(fill="x", pady=(0, 10))
        self.cards.append(geom_card)
        self.i18n_widgets.append((geom_card, "sec_geometry"))

        self._add_entry_field(geom_card.body, "aspect", "aspect_help", self.aspect_var)
        self._add_entry_field(geom_card.body, "blur", "blur_help", self.blur_var)

        cell_row = tk.Frame(geom_card.body)
        cell_row.pack(fill="x", pady=(0, 12))
        self.themed_frames.append(cell_row)

        c_lbl = tk.Label(cell_row, font=("Segoe UI", 9, "bold"))
        c_lbl.pack(anchor="w", pady=(0, 4))
        self.themed_labels.append((c_lbl, "fg"))
        self.i18n_widgets.append((c_lbl, "cell_size"))

        inputs = tk.Frame(cell_row)
        inputs.pack(anchor="w")
        self.themed_frames.append(inputs)

        w_entry = self._make_entry(inputs, self.cell_w_var, width=8)
        w_entry.pack(side="left", ipady=4)
        sep = tk.Label(inputs, text="×", font=("Segoe UI", 10))
        sep.pack(side="left", padx=8)
        self.themed_labels.append((sep, "muted"))
        h_entry = self._make_entry(inputs, self.cell_h_var, width=8)
        h_entry.pack(side="left", ipady=4)

        c_help = tk.Label(cell_row, font=("Segoe UI", 8))
        c_help.pack(anchor="w", pady=(3, 0))
        self.themed_labels.append((c_help, "muted"))
        self.i18n_widgets.append((c_help, "cell_size_help"))

        exp_card = CollapsibleCard(self.adv_container, "", self._theme(), expanded=True)
        exp_card.pack(fill="x", pady=(0, 10))
        self.cards.append(exp_card)
        self.i18n_widgets.append((exp_card, "sec_export"))

        fmt_row = tk.Frame(exp_card.body)
        fmt_row.pack(fill="x", pady=(0, 12))
        self.themed_frames.append(fmt_row)

        f_lbl = tk.Label(fmt_row, font=("Segoe UI", 9, "bold"))
        f_lbl.pack(anchor="w", pady=(0, 4))
        self.themed_labels.append((f_lbl, "fg"))
        self.i18n_widgets.append((f_lbl, "export_format"))

        fmt_btns = tk.Frame(fmt_row)
        fmt_btns.pack(anchor="w")
        self.themed_frames.append(fmt_btns)

        self.fmt_buttons: dict[str, tk.Button] = {}
        for fmt in ("mp4", "webm"):
            btn = tk.Button(fmt_btns, text=fmt.upper(), relief="flat", bd=0, padx=14, pady=5, cursor="hand2", command=lambda f=fmt: self._select_format(f))
            btn.pack(side="left", padx=(0, 6))
            self.fmt_buttons[fmt] = btn

        f_help = tk.Label(fmt_row, font=("Segoe UI", 8))
        f_help.pack(anchor="w", pady=(3, 0))
        self.themed_labels.append((f_help, "muted"))
        self.i18n_widgets.append((f_help, "export_format_help"))

        self._add_check_field(exp_card.body, "keep_audio", "keep_audio_help", self.keep_audio_var)

    def _bind_sync(self) -> None:
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self) -> None:
        self.cancel_flag = True
        self.root.destroy()

    def _on_mousewheel(self, event: tk.Event) -> None:
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _switch_tab(self, tab: str) -> None:
        self.active_tab = tab
        if tab == "basic":
            self.adv_container.pack_forget()
            self.basic_container.pack(fill="both", expand=True)
        else:
            self.basic_container.pack_forget()
            self.adv_container.pack(fill="both", expand=True)
        self.canvas.yview_moveto(0)
        if hasattr(self, "cancel_btn"):
            self._apply_theme()        

    def _select_preset(self, key: str) -> None:
        self.preset_key = key
        self.chars_var.set(PRESETS[key])
        self._apply_theme()

    def _select_format(self, fmt: str) -> None:
        self.format_var.set(fmt)
        self._apply_theme()

    def _toggle_theme(self) -> None:
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self._apply_language()
        self._apply_theme()

    def _toggle_lang(self) -> None:
        self.lang = "en" if self.lang == "ru" else "ru"
        self._apply_language()
        self._apply_theme()

    def _apply_language(self) -> None:
        for widget, key in self.i18n_widgets:
            if isinstance(widget, CollapsibleCard):
                widget.set_title(self._t(key))
            else:
                widget.config(text=self._t(key))

        t_name = self._t("theme_dark") if self.theme_name == "dark" else self._t("theme_light")
        self.theme_btn.config(text=f"{self._t('theme_lbl')}: {t_name}")
        self.lang_btn.config(text=f"{self._t('lang_lbl')}: {self.lang.upper()}")
        self._update_status_label()

    def _update_status_label(self) -> None:
        if self.status_key == "exporting":
            self.status_lbl.config(text=self.status_extra)
        else:
            self.status_lbl.config(text=self._t(self.status_key))

    def _apply_theme(self) -> None:
        th = self._theme()
        self.root.config(bg=th["bg"])
        self.canvas.config(bg=th["bg"])
        self.prog_bg.config(bg=th["trough"])
        self.prog_fill.config(bg=th["accent"])

        for f in self.themed_frames:
            f.config(bg=th["bg"])

        for lbl, role in self.themed_labels:
            parent_bg = lbl.master.cget("bg") if isinstance(lbl.master, tk.Frame) else th["bg"]
            lbl.config(bg=parent_bg, fg=th[role])

        for entry in self.themed_entries:
            entry.config(
                bg=th["field"],
                fg=th["fg"],
                insertbackground=th["fg"],
                highlightthickness=1,
                highlightbackground=th["border"],
                highlightcolor=th["border_focus"],
            )

        for cb in self.themed_checks:
            parent_bg = cb.master.cget("bg") if isinstance(cb.master, tk.Frame) else th["bg"]
            cb.config(
                bg=parent_bg,
                fg=th["fg"],
                activebackground=parent_bg,
                activeforeground=th["fg"],
                selectcolor=th["field"],
            )

        for sc in self.themed_scales:
            parent_bg = sc.master.cget("bg") if isinstance(sc.master, tk.Frame) else th["bg"]
            sc.config(
                bg=parent_bg,
                troughcolor=th["trough"],
                activebackground=th["accent_hover"],
                relief="flat",
                bd=0,
                highlightthickness=1,
                highlightbackground=th["border"],
                highlightcolor=th["border_focus"],
                
            )

        for card in self.cards:
            if isinstance(card, CollapsibleCard):
                card.apply_theme(th)
            else:
                card.config(
                    bg=th["card"],
                    highlightthickness=1,
                    highlightbackground=th["border"],
                )

        for btn, active in [
            (self.basic_tab_btn, self.active_tab == "basic"),
            (self.adv_tab_btn, self.active_tab == "advanced"),
        ]:
            btn.config(
                bg=th["card_alt"] if active else th["bg"],
                fg=th["fg"] if active else th["muted"],
                activebackground=th["card_alt"],
                activeforeground=th["fg"],
                highlightthickness=1 if active else 0,
                highlightbackground=th["border_focus"] if active else th["bg"],
            )

        for key, btn in self.preset_buttons.items():
            active = key == self.preset_key
            btn.config(
                bg=th["accent"] if active else th["card_alt"],
                fg="#ffffff" if active else th["fg"],
                activebackground=th["accent_hover"] if active else th["border"],
                activeforeground="#ffffff" if active else th["fg"],
                highlightthickness=1,
                highlightbackground=th["accent"] if active else th["border"],
            )

        for fmt, btn in self.fmt_buttons.items():
            active = fmt == self.format_var.get()
            btn.config(
                bg=th["accent"] if active else th["card_alt"],
                fg="#ffffff" if active else th["fg"],
                activebackground=th["accent_hover"] if active else th["border"],
                activeforeground="#ffffff" if active else th["fg"],
                highlightthickness=1,
                highlightbackground=th["accent"] if active else th["border"],
            )

        for btn in (self.theme_btn, self.lang_btn, self.browse_btn, self.export_btn, self.reset_btn):
            btn.config(
                bg=th["card_alt"],
                fg=th["fg"],
                activebackground=th["border"],
                activeforeground=th["fg"],
                highlightthickness=1,
                highlightbackground=th["border"],
            )

        self.cancel_btn.config(
            bg=th["card"],
            fg=th["fg"],
            disabledforeground=th["muted"],
            activebackground=th["card_alt"],
            activeforeground=th["fg"],
            highlightthickness=1,
            highlightbackground=th["border"],
        )

        self.play_btn.config(
            bg=th["accent"],
            fg="#ffffff",
            activebackground=th["accent_hover"],
            activeforeground="#ffffff",
            highlightthickness=0,
        )
        self._apply_dwm_titlebar(th["dwm_dark"])

        
    def _apply_dwm_titlebar(self, dark: int) -> None:
        if os.name != "nt":
            return
        self.root.update_idletasks()
        hwnd = ctypes.windll.user32.FindWindowW(None, "asciily")
        if hwnd:
            val = ctypes.c_int(dark)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), 4)
            swp = 0x0002 | 0x0001 | 0x0004 | 0x0020
            ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, swp)

    def _set_progress(self, pct: float) -> None:
        pct = max(0.0, min(100.0, pct))
        total_w = max(1, self.prog_bg.winfo_width())
        self.prog_fill.config(width=int(total_w * pct / 100.0))
        self.pct_lbl.config(text=f"{int(round(pct))}%")

    def _pick_input(self) -> None:
        path = filedialog.askopenfilename(
            title=self._t("file_placeholder"),
            filetypes=[("Video files", "*.mp4 *.mkv *.mov *.avi *.webm"), ("All files", "*.*")],
        )
        if path:
            self.input_var.set(path)

    def _build_config(self) -> RenderConfig | None:
        path = clean_path(self.input_var.get())
        if not path or not os.path.isfile(path):
            messagebox.showerror("asciily", self._t("err_file"))
            return None
        try:
            cols = max(20, int(float(self.cols_var.get().replace(",", "."))))
            glow = float(self.glow_var.get().replace(",", "."))
            threshold = float(self.threshold_var.get().replace(",", "."))
            aspect = float(self.aspect_var.get().replace(",", "."))
            blur = max(0.1, float(self.blur_var.get().replace(",", ".")))
            cell_w = max(2, int(float(self.cell_w_var.get().replace(",", "."))))
            cell_h = max(4, int(float(self.cell_h_var.get().replace(",", "."))))
        except ValueError:
            messagebox.showerror("asciily", self._t("err_num"))
            return None

        return RenderConfig(
            input_path=path,
            cols=cols,
            chars=self.chars_var.get() or DEFAULT_CHARS,
            threshold=threshold,
            glow=glow,
            aspect_scale=aspect,
            cell_w=cell_w,
            cell_h=cell_h,
            blur_sigma=blur,
            loop=bool(self.loop_var.get()),
            no_audio=not bool(self.audio_var.get()),
        )

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.play_btn.config(state=state)
        self.export_btn.config(state=state)
        self.cancel_btn.config(state="normal" if busy else "disabled")

    def _start_play(self) -> None:
        config = self._build_config()
        if not config:
            return
        self._set_busy(True)
        self.status_key = "playing"
        self._update_status_label()

        def run() -> None:
            try:
                play_video(config)
            except Exception as exc:
                self.root.after(0, lambda: messagebox.showerror("asciily", str(exc)))
            finally:
                self.root.after(0, lambda: (self._set_busy(False), setattr(self, "status_key", "ready"), self._update_status_label()))

        self.worker = threading.Thread(target=run, daemon=True)
        self.worker.start()

    def _start_export(self) -> None:
        config = self._build_config()
        if not config:
            return
        ext = self.format_var.get()
        out_path = filedialog.asksaveasfilename(
            defaultextension=f".{ext}",
            filetypes=[(ext.upper(), f"*.{ext}")],
        )
        if not out_path:
            return

        self.cancel_flag = False
        self._set_progress(0.0)
        self._set_busy(True)
        self.status_key = "exporting"
        self.status_extra = self._t("exporting").format(done=0, total="?")
        self._update_status_label()

        def on_progress(done: int, total: int) -> None:
            pct = (done / total * 100.0) if total > 0 else 0.0
            msg = self._t("exporting").format(done=done, total=total or "?")

            def update() -> None:
                self._set_progress(pct)
                self.status_extra = msg
                self._update_status_label()

            self.root.after(0, update)

        def run() -> None:
            try:
                saved = export_video(
                    config=config,
                    output_path=out_path,
                    keep_audio=bool(self.keep_audio_var.get()),
                    progress_callback=on_progress,
                    cancel_check=lambda: self.cancel_flag,
                )
                self.root.after(0, lambda: (self._set_progress(100.0), messagebox.showinfo("asciily", self._t("saved").format(path=saved))))
            except Exception as exc:
                self.root.after(0, lambda: messagebox.showerror("asciily", str(exc)))
            finally:
                self.root.after(0, lambda: (self._set_busy(False), setattr(self, "status_key", "ready"), self._update_status_label()))

        self.worker = threading.Thread(target=run, daemon=True)
        self.worker.start()

    

    def _cancel_export(self) -> None:
        self.cancel_flag = True
        self.status_key = "cancelling"
        self._update_status_label()



    def _cancel_export(self) -> None:
        self.cancel_flag = True
        self.status_key = "cancelling"
        self._update_status_label()

    def _reset_defaults(self) -> None:
        self._syncing = True
        try:
            self.cols_var.set("200")
            self.glow_var.set("0.95")
            self.threshold_var.set("10.0")
            self.preset_key = "dense"
            self.chars_var.set(DEFAULT_CHARS)
            self.audio_var.set(True)
            self.loop_var.set(True)
            self.aspect_var.set("0.52")
            self.blur_var.set("1.6")
            self.cell_w_var.set("6")
            self.cell_h_var.set("10")
            self.format_var.set("mp4")
            self.keep_audio_var.set(True)
        finally:
            self._syncing = False

        for sc, default_val in zip(self.themed_scales, (200, 0.95, 10.0)):
            sc.set(default_val)

        self._set_progress(0.0)
        self.status_key = "ready"
        self.status_extra = ""
        self._update_status_label()
        self._apply_theme()



def main() -> None:
    root = tk.Tk()
    AsciilyApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()