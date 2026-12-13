#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Hugo Haroldo
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rebobina: player de áudio e vídeo (GTK 3 na interface, libmpv na reprodução)."""

import locale
import math
import os
import re
import sys

# O vídeo é embutido por ID de janela X11; precisa valer antes de o Gdk ser importado.
os.environ["GDK_BACKEND"] = "x11"

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkX11", "3.0")
# Ao ser importado, o Gdk lê sys.argv como UTF-8 e quebra com nomes de arquivo antigos.
argv, sys.argv = sys.argv, sys.argv[:1]
from gi.repository import Gdk, GdkX11, Gio, GLib, Gtk, Pango  # noqa: E402,F401
sys.argv = argv

APP_ID = "io.github.hugoharoldo.Rebobina"
SPEED_MIN, SPEED_MAX = 0.1, 10.0

# Verde e azul do prompt do terminal sobre carvão.
STYLE = b"""
@define-color green #33d17a;
@define-color blue #739fcf;
@define-color background #1b1b1f;
@define-color surface #2e2e33;
@define-color hover #393940;
@define-color deep #0b0b0d;
@define-color text #e6e6e9;
@define-color muted #8b8b93;

window.player { background-color: @background; color: @text; }
window.player label { color: @text; }
window.player label.time { color: @green; font-size: 90%; }
window.player label.muted { color: @muted; font-size: 90%; }
window.player label.brand { font-weight: bold; }
window.player label.title { font-size: 115%; }

window.player .card { background: @deep; border-radius: 12px; }
window.player .badge { background: @green; color: @background; border-radius: 8px; padding: 6px; }
window.player .note { color: @muted; }

window.player button {
    background: @surface;
    color: @text;
    border: 1px solid transparent;
    border-radius: 999px;
    box-shadow: none;
    text-shadow: none;
    min-width: 22px;
    min-height: 22px;
    padding: 7px;
}
window.player button:hover { background: @hover; }
window.player button:active { background: @blue; color: @background; }
window.player button.pill { padding: 6px 12px; }
window.player button.play { background: @green; color: @background; min-width: 30px; min-height: 30px; }
window.player button.play:hover { border-color: @text; }
window.player button.active { background: @blue; color: @background; }
window.player button.value { background: transparent; padding: 0 6px; min-height: 0; }
window.player button.value label { color: @green; font-size: 85%; font-weight: bold; }
window.player button.value:hover { background: @hover; }
window.player.compact button { padding: 4px; }
window.player.compact button.pill { padding: 4px 6px; }
window.player.compact button.value { padding: 0 2px; }

window.player .playlist, window.player .playlist list { background: @deep; }
window.player .playlist row { padding: 6px 10px; border-radius: 8px; }
window.player .playlist row:hover { background: @surface; }
window.player .playlist row.current { background: @surface; }
window.player .playlist row.current label { color: @green; font-weight: bold; }

window.player scale { padding: 8px 6px; }
window.player scale trough { background: @hover; border: none; border-radius: 999px; min-height: 5px; }
window.player scale highlight { background: @blue; border: none; border-radius: 999px; }
window.player scale slider {
    background: @blue;
    border: none;
    border-radius: 999px;
    box-shadow: none;
    min-width: 12px;
    min-height: 12px;
    margin: -4px;
}
window.player scale.progress highlight, window.player scale.progress slider { background: @green; }
"""


def position_to_speed(position):
    """Posição da barra (-1 a 1) -> velocidade (0.1x a 10x), em escala logarítmica."""
    return round(min(SPEED_MAX, max(SPEED_MIN, 10.0 ** position)), 2)


def speed_to_position(speed):
    return math.log10(min(SPEED_MAX, max(SPEED_MIN, speed)))


def format_time(seconds):
    seconds = max(0, int(seconds or 0))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def last_folder_file():
    return os.path.join(GLib.get_user_config_dir(), "rebobina", "ultima-pasta")


def is_audio(path):
    content_type, _uncertain = Gio.content_type_guess(path, None)
    return content_type.startswith("audio/")


def is_media(path):
    content_type, _uncertain = Gio.content_type_guess(path, None)
    # M3U e PLS contam como "audio/", mas o mpv os expandiria e desalinharia a lista.
    if "mpegurl" in content_type or "scpls" in content_type:
        return False
    return content_type.startswith(("audio/", "video/"))


def natural_key(name):
    """Ordena "faixa 2" antes de "faixa 10", sem diferenciar maiúsculas."""
    return [int(part) if part.isdecimal() else part.casefold()
            for part in re.split(r"(\d+)", name)], name


def folder_playlist(path):
    """Áudios e vídeos da pasta do arquivo, e a posição dele na lista."""
    if not (os.path.isfile(path) and is_media(path)):
        return [path], 0
    target = os.path.abspath(path)
    folder, chosen = os.path.split(target)
    try:
        with os.scandir(folder) as entries:
            names = [entry.name for entry in entries
                     if entry.name == chosen
                     or (not entry.name.startswith(".") and entry.is_file() and is_media(entry.name))]
    except OSError:
        return [path], 0
    if chosen not in names:
        return [path], 0
    names.sort(key=natural_key)
    return [os.path.join(folder, name) for name in names], names.index(chosen)


def save_last_folder(path, store):
    """Guarda a pasta de um áudio local; vídeos e endereços de rede não contam."""
    if not (os.path.isfile(path) and is_audio(path)):
        return
    try:
        os.makedirs(os.path.dirname(store), exist_ok=True)
        with open(store, "wb") as file:
            file.write(os.fsencode(os.path.dirname(os.path.abspath(path))))
    except OSError as error:
        print(f"Não foi possível guardar a última pasta: {error}", file=sys.stderr)


def load_last_folder(store):
    try:
        with open(store, "rb") as file:
            folder = os.fsdecode(file.read())
    except OSError:
        return None
    return folder if os.path.isdir(folder) else None


class PlayerWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Rebobina")
        self.set_default_size(900, 560)
        self.set_icon_name("multimedia-player")
        self.mpv = None
        self.fullscreen_on = False
        self.updating = False  # evita que a atualização da tela vire um "seek"
        self.wide_width = self.compact_width = 0
        self.cursor_timer = None
        self.playlist = []
        self.current_row = None
        self._load_style()
        self._build_ui()
        self.show_all()
        self.playlist_panel.hide()
        self.stack.set_visible_child_name("audio")
        self._measure_widths()
        self._start_mpv()

        self.connect("key-press-event", self._on_key)
        self.connect("window-state-event", self._on_window_state)
        self.connect("destroy", self._on_destroy)
        self.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.COPY)
        self.drag_dest_add_uri_targets()
        self.connect("drag-data-received", self._on_drop)
        self.timer = GLib.timeout_add(200, self._refresh)

    # ---------- interface ----------

    def _load_style(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(STYLE)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.get_style_context().add_class("player")

    def _style(self, widget, name):
        widget.get_style_context().add_class(name)
        return widget

    def _button(self, icon, tooltip, callback):
        button = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
        button.set_tooltip_text(tooltip)
        button.set_can_focus(False)
        button.set_valign(Gtk.Align.CENTER)
        button.connect("clicked", lambda _b: callback())
        return button

    def _scale(self, low, high, step, callback):
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, step)
        scale.set_draw_value(False)
        scale.set_can_focus(False)
        scale.connect("value-changed", callback)
        return scale

    def _label(self, text, style):
        return self._style(Gtk.Label(label=text), style)

    def _build_audio_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        page.set_border_width(12)

        header = Gtk.Box(spacing=10)
        badge = self._style(Gtk.Box(), "badge")
        badge.add(Gtk.Image.new_from_icon_name("multimedia-volume-control-symbolic", Gtk.IconSize.BUTTON))
        header.pack_start(badge, False, False, 0)
        header.pack_start(self._label("REBOBINA", "brand"), False, False, 0)
        page.pack_start(header, False, False, 0)

        card = self._style(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "card")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        content.set_valign(Gtk.Align.CENTER)
        content.set_border_width(12)
        note = self._style(Gtk.Image.new_from_icon_name("audio-x-generic-symbolic", Gtk.IconSize.DIALOG), "note")
        note.set_pixel_size(40)
        content.pack_start(note, False, False, 0)
        self.title_label = self._label("", "title")
        self.title_label.set_line_wrap(True)
        self.title_label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.title_label.set_justify(Gtk.Justification.CENTER)
        self.title_label.set_lines(2)
        self.title_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.title_label.set_max_width_chars(48)
        content.pack_start(self.title_label, False, False, 0)
        self.subtitle_label = self._label("", "muted")
        self.subtitle_label.set_line_wrap(True)
        self.subtitle_label.set_justify(Gtk.Justification.CENTER)
        content.pack_start(self.subtitle_label, False, False, 0)
        card.pack_start(content, True, True, 0)
        page.pack_start(card, True, True, 0)

        self._set_media("Abra um arquivo", "ou arraste para cá")
        return page

    def _set_media(self, title, subtitle):
        self.title_label.set_text(title)
        self.subtitle_label.set_text(subtitle)

    def _build_ui(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(root)

        self.stack = Gtk.Stack()
        self.video = Gtk.DrawingArea()
        self.video.connect("draw", self._paint_black)
        video_box = Gtk.EventBox()
        video_box.add(self.video)
        video_box.connect("button-press-event", self._on_video_click)
        video_box.add_events(Gdk.EventMask.POINTER_MOTION_MASK)
        video_box.connect("motion-notify-event", lambda *_a: self._show_cursor())
        self.stack.add_named(video_box, "video")
        audio_box = Gtk.EventBox()
        audio_box.add(self._build_audio_page())
        audio_box.connect("button-press-event", self._on_video_click)
        self.stack.add_named(audio_box, "audio")
        content = Gtk.Box()
        content.pack_start(self.stack, True, True, 0)
        content.pack_start(self._build_playlist(), False, False, 0)
        root.pack_start(content, True, True, 0)

        self.controls = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.controls.set_border_width(12)
        root.pack_start(self.controls, False, False, 0)

        # Linha 1: tempos sobre a barra de progresso.
        times = Gtk.Box()
        self.time_label = self._label("00:00", "time")
        self.duration_label = self._label("00:00", "time")
        times.pack_start(self.time_label, False, False, 6)
        times.pack_end(self.duration_label, False, False, 6)
        self.controls.pack_start(times, False, False, 0)
        self.seek = self._style(self._scale(0, 1, 0.1, self._on_seek), "progress")
        self.controls.pack_start(self.seek, False, False, 0)

        # Linha 2: botões, velocidade (no centro) e volume.
        row = Gtk.Box(spacing=8)
        self.controls.pack_start(row, False, False, 0)

        buttons = Gtk.Box(spacing=6)
        buttons.pack_start(self._button("document-open-symbolic", "Abrir (Ctrl+O)", self.choose_files), False, False, 0)
        buttons.pack_start(self._button("media-skip-backward-symbolic", "Anterior (P)", self.previous), False, False, 0)
        self.play_button = self._style(
            self._button("media-playback-start-symbolic", "Tocar/pausar (espaço)", self.toggle_pause), "play")
        buttons.pack_start(self.play_button, False, False, 0)
        buttons.pack_start(self._button("media-skip-forward-symbolic", "Próximo (N)", self.next), False, False, 0)
        buttons.pack_start(self._button("view-fullscreen-symbolic", "Tela cheia (F)", self.toggle_fullscreen), False, False, 0)
        self.reverse_button = self._button(
            "media-seek-backward-symbolic", "Reproduzir ao contrário (R)", self.toggle_direction)
        buttons.pack_start(self.reverse_button, False, False, 0)
        self.playlist_button = self._button("view-list-symbolic", "Mostrar playlist (L)", self.toggle_playlist)
        buttons.pack_start(self.playlist_button, False, False, 0)
        self.playlist_open = False
        self.buttons = buttons
        row.pack_start(buttons, False, False, 0)

        speed_box = Gtk.Box(spacing=4)
        speed_box.set_valign(Gtk.Align.CENTER)
        self.speed = self._scale(-1, 1, 0.01, self._on_speed)
        self.speed.set_value(0)
        self.speed.set_tooltip_text("Velocidade: 0.1x a 10x ([ e ])")
        self.speed.set_size_request(120, -1)
        self.speed_label = self._style(Gtk.Button(label="1.00x"), "value")
        self.speed_label.set_tooltip_text("Velocidade atual. Clique para voltar a 1x (Backspace)")
        self.speed_label.set_can_focus(False)
        self.speed_label.get_child().set_width_chars(6)
        self.speed_label.connect("clicked", lambda _b: self.speed.set_value(0))
        reset = self._style(Gtk.Button(label="1x"), "pill")
        reset.set_tooltip_text("Velocidade normal (Backspace)")
        reset.set_can_focus(False)
        reset.set_valign(Gtk.Align.CENTER)
        reset.connect("clicked", lambda _b: self.speed.set_value(0))
        self.reset_button = reset
        speed_box.pack_start(reset, False, False, 0)
        speed_box.pack_start(self.speed, False, False, 0)
        speed_box.pack_start(self.speed_label, False, False, 0)
        volume_box = Gtk.Box(spacing=4)
        self.mute_button = self._button("audio-volume-high-symbolic", "Mudo (M)", self.toggle_mute)
        self.volume = self._scale(0, 100, 1, self._on_volume)
        self.volume.set_value(100)
        self.volume.set_size_request(90, -1)
        self.volume_label = self._label("100%", "muted")
        self.volume_label.set_width_chars(5)
        volume_box.pack_start(self.mute_button, False, False, 0)
        volume_box.pack_start(self.volume, False, False, 0)
        volume_box.pack_start(self.volume_label, False, False, 0)
        row.pack_end(volume_box, False, False, 0)
        # Empacotado depois pelo fim: fica logo antes do volume.
        row.pack_end(speed_box, False, False, 4)
        # Em janelas estreitas as barras encurtam e o percentual sai.
        self.connect("size-allocate", self._on_resize)

    # ---------- playlist ----------

    def _build_playlist(self):
        self.playlist_panel = self._style(Gtk.ScrolledWindow(), "playlist")
        self.playlist_panel.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.playlist_panel.set_size_request(240, -1)
        # Sem isto o painel herda a expansão das linhas e fica solto no meio da área.
        self.playlist_panel.set_hexpand(False)
        self.playlist_list = Gtk.ListBox()
        self.playlist_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self.playlist_list.set_can_focus(False)
        self.playlist_list.connect("row-activated", lambda _list, row: self.play_index(row.get_index()))
        self.playlist_panel.add(self.playlist_list)
        return self.playlist_panel

    def _fill_playlist(self, paths):
        self.playlist = list(paths)
        self.current_row = None
        for row in self.playlist_list.get_children():
            row.destroy()
        for number, path in enumerate(self.playlist, 1):
            name = GLib.filename_display_basename(path)
            label = Gtk.Label(label=f"{number}. {name}", xalign=0)
            label.set_ellipsize(Pango.EllipsizeMode.END)
            label.set_max_width_chars(1)  # a largura é a do painel, não a do nome
            label.set_hexpand(True)
            row = Gtk.ListBoxRow()
            row.set_can_focus(False)
            row.set_tooltip_text(name)
            row.add(label)
            self.playlist_list.add(row)
        self.playlist_list.show_all()

    def _highlight_current(self):
        # Um M3U aberto vira várias faixas dentro do mpv: relê a lista dele.
        if (self.mpv.playlist_count or 0) != len(self.playlist):
            self._fill_playlist([item["filename"] for item in self.mpv.playlist])
        position = self.mpv.playlist_pos
        row = None
        if position is not None and position >= 0:
            row = self.playlist_list.get_row_at_index(position)
        if row is self.current_row:
            return
        if self.current_row:
            self.current_row.get_style_context().remove_class("current")
        self.current_row = row
        if row:
            row.get_style_context().add_class("current")
            GLib.idle_add(self._scroll_to_current)

    def _scroll_to_current(self):
        if self.current_row and self.playlist_panel.get_visible():
            area = self.current_row.get_allocation()
            self.playlist_panel.get_vadjustment().clamp_page(area.y, area.y + area.height)
        return False

    def toggle_playlist(self):
        self.playlist_open = not self.playlist_open
        context = self.playlist_button.get_style_context()
        if self.playlist_open:
            context.add_class("active")
        else:
            context.remove_class("active")
        self.playlist_button.set_tooltip_text(
            "Esconder playlist (L)" if self.playlist_open else "Mostrar playlist (L)")
        self._show_playlist()

    def _show_playlist(self):
        self.playlist_panel.set_visible(self.playlist_open and not self.fullscreen_on)
        GLib.idle_add(self._scroll_to_current)

    def play_index(self, index):
        self.set_backward(False)
        self.mpv.command("playlist-play-index", index)
        self.mpv.pause = False

    def _measure_widths(self):
        """Larguras mínimas dos dois modos; dependem da fonte e do tema."""
        self._set_compact(True)
        # Aplica o estilo da classe "compact" antes de medir.
        Gtk.StyleContext.reset_widgets(self.get_screen())
        self.compact_width = self.controls.get_preferred_width()[0]
        self._set_compact(False)
        Gtk.StyleContext.reset_widgets(self.get_screen())
        self.wide_width = self.controls.get_preferred_width()[0]

    def do_get_preferred_width(self):
        minimum, natural = Gtk.ApplicationWindow.do_get_preferred_width(self)
        # O modo largo não pode impedir a janela de estreitar até o compacto.
        if self.compact_width:
            minimum = min(minimum, self.compact_width)
        return minimum, natural

    def _on_resize(self, _widget, allocation):
        wide = allocation.width >= self.wide_width + 12
        if self.volume_label.get_visible() != wide:
            GLib.idle_add(self._set_compact, not wide)

    def _set_compact(self, compact):
        self.volume_label.set_visible(not compact)
        self.buttons.set_spacing(2 if compact else 6)
        context = self.get_style_context()
        if compact:
            context.add_class("compact")
        else:
            context.remove_class("compact")
        self.speed.set_size_request(40 if compact else 120, -1)
        self.volume.set_size_request(40 if compact else 90, -1)
        return False

    def _paint_black(self, _widget, context):
        context.set_source_rgb(0, 0, 0)
        context.paint()
        return False

    # ---------- reprodução ----------

    def _start_mpv(self):
        import mpv

        # libmpv exige separador decimal "."; o GTK troca o locale ao ser importado.
        locale.setlocale(locale.LC_NUMERIC, "C")
        self.video.realize()
        self.mpv = mpv.MPV(
            wid=str(self.video.get_window().get_xid()),
            input_default_bindings=False,
            input_vo_keyboard=False,
            input_cursor=False,
            keep_open="yes",
            idle="yes",
            hwdec="auto-safe",
            # Só saídas que respeitam "wid"; a alternativa "sdl" abre outra janela.
            vo="gpu,xv,x11",
            gpu_sw="yes",
            gpu_context="x11egl",
            # Sem isto a capa do álbum não aparece.
            audio_display="embedded-first",
            # Todo arquivo carregado posiciona no início e aplica o sentido atual.
            start="0",
            audio_client_name="Rebobina",
            # Sem isto o mpv silencia o áudio fora de 0.25x a 4x.
            af=f"scaletempo2=min-speed={SPEED_MIN}:max-speed={SPEED_MAX}",
        )

        @self.mpv.event_callback("end-file")
        def on_end_file(event):
            if event.data.reason == mpv.MpvEventEndFile.ERROR:
                GLib.idle_add(self._show_error)

        @self.mpv.event_callback("file-loaded")
        def on_file_loaded(_event):
            GLib.idle_add(self._reset_start)

    @property
    def backward(self):
        return self.mpv.play_direction == "backward"

    def set_backward(self, backward):
        if backward == self.backward:
            return
        # Ao contrário, parar no início em vez de pular para o próximo arquivo.
        if backward:
            self.mpv.keep_open = "always"
        # A decodificação por hardware não é confiável voltando.
        self.mpv.hwdec = "no" if backward else "auto-safe"
        self.mpv.play_direction = "backward" if backward else "forward"
        # Só depois de mudar o sentido, senão o mpv pula de faixa sozinho.
        if not backward:
            self.mpv.keep_open = "yes"
        # A seta aponta para o sentido que o próximo clique vai aplicar.
        self._set_icon(self.reverse_button,
                       "media-seek-forward-symbolic" if backward else "media-seek-backward-symbolic")
        self.reverse_button.set_tooltip_text(
            "Voltar ao sentido normal (R)" if backward else "Reproduzir ao contrário (R)")
        context = self.reverse_button.get_style_context()
        if backward:
            context.add_class("active")
        else:
            context.remove_class("active")

    def toggle_direction(self):
        self.speed.set_value(0)  # todo clique volta a velocidade para 1x
        position = self.mpv.time_pos
        # Parado no início voltando também conta: o mpv nem sempre marca eof ali.
        ended = self.mpv.eof_reached or (self.backward and self.mpv.pause and (position or 0) < 0.5)
        self.set_backward(not self.backward)
        if self.backward and (ended or self._near_end(position)):
            self._play_from_end()
            return
        # Reposicionar faz o mpv aplicar o novo sentido na hora.
        if position is not None:
            self._seek_to(position)
        # Parado numa ponta do arquivo: inverter já sai tocando.
        if ended:
            self.mpv.pause = False

    def _near_end(self, position):
        duration = self.mpv.duration
        return position is not None and duration is not None and position >= duration - 0.5

    def _seek_to(self, position):
        duration = self.mpv.duration
        # Voltando, o mpv trava se partir do fim exato.
        if self.backward and duration:
            position = min(position, duration - 0.5)
        # Texto com casas fixas: o mpv rejeita "1e-15" e conta negativos a partir do fim.
        self.mpv.command_async("seek", f"{max(position, 0):.6f}", "absolute+exact")

    def _play_from_end(self):
        """Recarrega a faixa já no fim, para tocar ao contrário a partir dele."""
        index = self.mpv.playlist_pos
        if index is None or index < 0:
            index = (self.mpv.playlist_count or 1) - 1
        self.mpv.start = "100%"
        self.mpv.command("playlist-play-index", index)
        self.mpv.pause = False

    def _reset_start(self):
        self.mpv.start = "0"
        return False

    def open_paths(self, paths):
        if not paths:
            return
        self.set_backward(False)
        chosen = paths[0]
        save_last_folder(chosen, last_folder_file())
        index = 0
        if len(paths) == 1:
            paths, index = folder_playlist(chosen)
        self.mpv.command("stop")
        for path in paths:
            # loadfile() do python-mpv exige UTF-8; command() aceita os bytes.
            self.mpv.command("loadfile", os.fsencode(path), "append")
        self.mpv.command("playlist-play-index", index)
        self.mpv.pause = False
        self._fill_playlist(paths)
        self._set_media(GLib.filename_display_basename(chosen), "Reprodução de áudio")

    def _show_error(self):
        self.set_title("Rebobina")
        self._set_media("Não foi possível tocar este arquivo", "")
        self.stack.set_visible_child_name("audio")
        return False

    def toggle_pause(self):
        if self.mpv.idle_active:
            self.choose_files()
        elif self.mpv.eof_reached:
            # Recomeça pela ponta certa conforme o sentido.
            if self.backward:
                self._play_from_end()
            else:
                self.mpv.seek(0, "absolute")
                self.mpv.pause = False
        else:
            self.mpv.pause = not self.mpv.pause

    def toggle_mute(self):
        self.mpv.mute = not self.mpv.mute

    def previous(self):
        position = self.mpv.playlist_pos
        count = self.mpv.playlist_count or 0
        if position is None or count < 2:
            return
        # -1: a última faixa falhou; a anterior a ela é a penúltima.
        target = count - 2 if position < 0 else position - 1
        if target >= 0:
            self.set_backward(False)
            self.mpv.command("playlist-play-index", target)
            self.mpv.pause = False

    def next(self):
        position = self.mpv.playlist_pos
        if position is not None and 0 <= position < (self.mpv.playlist_count or 0) - 1:
            self.set_backward(False)
            self.mpv.playlist_next()
            self.mpv.pause = False

    def seek_by(self, seconds):
        if self.mpv.idle_active:
            return
        position = self.mpv.time_pos
        if self.backward and position is not None:
            # Voltando, o salto relativo do mpv erra o alvo.
            self._seek_to(position + seconds)
        else:
            self.mpv.command_async("seek", seconds, "relative")

    def choose_files(self):
        dialog = Gtk.FileChooserNative.new("Abrir", self, Gtk.FileChooserAction.OPEN, None, None)
        dialog.set_select_multiple(True)
        folder = load_last_folder(last_folder_file())
        if folder:
            dialog.set_current_folder(folder)
        media = Gtk.FileFilter()
        media.set_name("Áudio e vídeo")
        media.add_mime_type("audio/*")
        media.add_mime_type("video/*")
        every = Gtk.FileFilter()
        every.set_name("Todos os arquivos")
        every.add_pattern("*")
        dialog.add_filter(media)
        dialog.add_filter(every)
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            self.open_paths(dialog.get_filenames())
        dialog.destroy()

    def _refresh(self):
        duration = self.mpv.duration or 0
        position = self.mpv.time_pos or 0
        self.updating = True
        self.seek.set_range(0, max(duration, 0.1))
        self.seek.set_value(position)
        self.updating = False
        self.time_label.set_text(format_time(position))
        self.duration_label.set_text(format_time(duration))

        playing = not (self.mpv.pause or self.mpv.idle_active or self.mpv.eof_reached)
        self._set_icon(self.play_button, "media-playback-pause-symbolic" if playing else "media-playback-start-symbolic")
        self._set_icon(self.mute_button, "audio-volume-muted-symbolic" if self.mpv.mute else "audio-volume-high-symbolic")

        if not self.mpv.idle_active:
            path = self.mpv.path
            if path:
                name = GLib.filename_display_basename(path)  # pode vir como bytes
                self.set_title(f"{name} — Rebobina")
                self._set_media(name, "Reprodução de áudio")
        # vo_configured só é verdadeiro quando há imagem (vídeo ou capa).
        self._highlight_current()
        has_image = not self.mpv.idle_active and self.mpv.vo_configured
        self.stack.set_visible_child_name("video" if has_image else "audio")
        return True

    def _set_icon(self, button, name):
        if button.get_image().get_icon_name()[0] != name:
            button.get_image().set_from_icon_name(name, Gtk.IconSize.BUTTON)

    # ---------- eventos ----------

    def _on_seek(self, scale):
        if not self.updating and self.mpv and not self.mpv.idle_active:
            if self.backward:
                self._seek_to(scale.get_value())
            else:
                self.mpv.command_async("seek", scale.get_value(), "absolute")

    def _on_volume(self, scale):
        value = round(scale.get_value())
        if self.mpv:
            self.mpv.volume = value
            self.mpv.mute = False
            self.volume_label.set_text(f"{value}%")

    def _on_speed(self, scale):
        value = position_to_speed(scale.get_value())
        if self.mpv:
            self.mpv.speed = value
            self.speed_label.get_child().set_text(f"{value:.2f}x")

    def _on_video_click(self, _widget, event):
        if event.button == 1 and event.type == Gdk.EventType._2BUTTON_PRESS:
            self.toggle_fullscreen()
        return True

    def toggle_fullscreen(self):
        if self.fullscreen_on:
            self.unfullscreen()
        else:
            self.fullscreen()

    def _on_window_state(self, _widget, event):
        self.fullscreen_on = bool(event.new_window_state & Gdk.WindowState.FULLSCREEN)
        self.controls.set_visible(not self.fullscreen_on)
        self._show_playlist()
        self._show_cursor()

    def _show_cursor(self):
        """Em tela cheia o cursor some após 2 s parado."""
        if self.cursor_timer:
            GLib.source_remove(self.cursor_timer)
            self.cursor_timer = None
        self.get_window().set_cursor(None)
        if self.fullscreen_on:
            self.cursor_timer = GLib.timeout_add(2000, self._hide_cursor)
        return False

    def _hide_cursor(self):
        self.cursor_timer = None
        self.get_window().set_cursor(Gdk.Cursor.new_from_name(self.get_display(), "none"))
        return False

    def change_volume(self, delta):
        self.volume.set_value(self.volume.get_value() + delta)
        self.mpv.mute = False  # no limite o valor não muda, mas a tecla tira o mudo

    def _on_key(self, _widget, event):
        key = Gdk.keyval_name(Gdk.keyval_to_lower(event.keyval))
        if event.state & Gdk.ModifierType.CONTROL_MASK:
            actions = {"o": self.choose_files, "q": self.destroy}
        else:
            actions = {
                "space": self.toggle_pause,
                "Left": lambda: self.seek_by(-5),
                "Right": lambda: self.seek_by(5),
                "Up": lambda: self.change_volume(5),
                "Down": lambda: self.change_volume(-5),
                "bracketleft": lambda: self.speed.set_value(self.speed.get_value() - 0.05),
                "bracketright": lambda: self.speed.set_value(self.speed.get_value() + 0.05),
                "BackSpace": lambda: self.speed.set_value(0),
                "m": self.toggle_mute,
                "n": self.next,
                "p": self.previous,
                "f": self.toggle_fullscreen,
                "r": self.toggle_direction,
                "l": self.toggle_playlist,
                "Escape": self.unfullscreen,
            }
        if key in actions:
            actions[key]()
            return True
        return False

    def _on_drop(self, _widget, context, _x, _y, data, _info, time):
        files = [Gio.File.new_for_uri(uri) for uri in data.get_uris()]
        self.open_paths([f.get_path() or f.get_uri() for f in files])
        Gtk.drag_finish(context, True, False, time)

    def _on_destroy(self, _widget):
        GLib.source_remove(self.timer)
        if self.cursor_timer:
            GLib.source_remove(self.cursor_timer)
        self.mpv.terminate()


class PlayerApp(Gtk.Application):
    """Instância única: abrir outro arquivo reaproveita a janela."""

    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_OPEN)
        self.window = None

    def _ensure_window(self):
        if self.window is None:
            self.window = PlayerWindow(self)
            self.window.connect("destroy", lambda _w: setattr(self, "window", None))
        self.window.present()

    def do_activate(self):
        self._ensure_window()

    def do_open(self, files, _n_files, _hint):
        self._ensure_window()
        self.window.open_paths([f.get_path() or f.get_uri() for f in files])


if __name__ == "__main__":
    GLib.set_prgname("rebobina")
    sys.exit(PlayerApp().run(sys.argv))
