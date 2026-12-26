import os
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"
os.environ["QT_SCALE_FACTOR"] = "1"

import sys, json, time, uuid, ctypes, html, hashlib, hmac, base64, threading, asyncio, re, webbrowser
from collections import deque
import win32gui, win32api, win32process, keyboard
import websockets
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QTextEdit,
    QLineEdit, QSystemTrayIcon, QMenu, QColorDialog,
    QMessageBox, QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QComboBox, QLabel, QGraphicsOpacityEffect
)
from PyQt6.QtCore import (
    Qt, QTimer, pyqtSignal, QObject, QRectF, QPointF, QPoint, QEvent,
    QPropertyAnimation, QEasingCurve, QVariantAnimation
)
from PyQt6.QtGui import (
    QPainter, QColor, QPolygonF, QTextCursor, QIcon, QAction,
    QFont, QFontMetrics, QPixmap, QImage, QPen
)

DEFAULT_BOX_GEOM = {"x": 8, "y": 62, "w": 475, "h": 228}
DEFAULT_INP_GEOM = {"x": 8, "y": 280, "w": 475, "h": 38}
DEFAULT_BTN_Y = 13
DEFAULT_BTN_SIZE = 42
BTN_X = {
    "full": {"left": 66,  "right": 120},
    "win":  {"left": 66,  "right": 120},
}
DEFAULT_BTN_X_MODE = "right"

DEFAULT_ROOM = "public"
DEFAULT_PASS = "public"
DEFAULT_LAYOUT = "old"

DEFAULT_URL = ""
DEFAULT_KEY = ""

EVENT_OBJECT_LOCATIONCHANGE = 0x800B
WINEVENT_OUTOFCONTEXT = 0x0000
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
VK_OEM_2 = 0xBF

WinEventProcType = ctypes.WINFUNCTYPE(
    None, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p,
    ctypes.c_long, ctypes.c_long, ctypes.c_uint, ctypes.c_uint
)

kernel32 = ctypes.windll.kernel32
user32 = ctypes.windll.user32
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
user32.CallNextHookEx.restype = ctypes.c_longlong

class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", ctypes.c_uint32),
                ("scanCode", ctypes.c_uint32),
                ("flags", ctypes.c_uint32),
                ("time", ctypes.c_uint32),
                ("dwExtraInfo", ctypes.c_void_p)]

def get_window_dpi_scale(hwnd):
    try:
        if hasattr(user32, "GetDpiForWindow"):
            v = user32.GetDpiForWindow(hwnd)
            if v: return v / 96.0
        hdc = user32.GetDC(hwnd)
        if hdc:
            v = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)
            user32.ReleaseDC(hwnd, hdc)
            if v: return v / 96.0
    except Exception:
        pass
    return 1.0

def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

APP_DIR = app_dir()
SETTINGS_FILE = os.path.join(APP_DIR, "Settings.json")

ROBLOX_COLORS = {
    "Красный (Bright red)": "#FD2943",
    "Синий (Bright blue)": "#01A2FF",
    "Зелёный (Earth green)": "#02B857",
    "Фиолетовый (Bright violet)": "#6B327C",
    "Оранжевый (Bright orange)": "#DA8541",
    "Жёлтый (Bright yellow)": "#F5CD30",
    "Розовый (Light reddish violet)": "#E8BAC8",
    "Бежевый (Brick yellow)": "#D7C59A",
    "Свой цвет (из палитры)...": "CUSTOM"
}

def build_app_icon():
    candidates = [
        os.path.join(getattr(sys, "_MEIPASS", APP_DIR), "icon.ico"),
        os.path.join(APP_DIR, "icon.ico"),
    ]
    for p in candidates:
        if os.path.exists(p):
            ic = QIcon(p)
            if not ic.isNull():
                return ic

    if getattr(sys, "frozen", False):
        try:
            shell32 = ctypes.windll.shell32
            gdi32 = ctypes.windll.gdi32
            hicon = shell32.ExtractIconW(0, sys.executable, 0)
            if hicon:
                size = 256
                hdc_screen = user32.GetDC(0)
                hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
                hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, size, size)
                gdi32.SelectObject(hdc_mem, hbmp)
                user32.DrawIconEx(hdc_mem, 0, 0, hicon, size, size, 0, None, 0x0003)

                class BITMAPINFOHEADER(ctypes.Structure):
                    _fields_ = [
                        ("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                        ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                        ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                        ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                        ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                        ("biClrImportant", ctypes.c_uint32),
                    ]
                bmi = BITMAPINFOHEADER()
                bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                bmi.biWidth = size
                bmi.biHeight = -size
                bmi.biPlanes = 1
                bmi.biBitCount = 32
                bmi.biCompression = 0
                buf = ctypes.create_string_buffer(size * size * 4)
                gdi32.GetDIBits(hdc_mem, hbmp, 0, size, buf, ctypes.byref(bmi), 0)
                gdi32.DeleteObject(hbmp)
                gdi32.DeleteDC(hdc_mem)
                user32.ReleaseDC(0, hdc_screen)
                user32.DestroyIcon(hicon)
                img = QImage(buf, size, size, QImage.Format.Format_ARGB32).copy()
                return QIcon(QPixmap.fromImage(img))
        except Exception:
            pass

    return QIcon()

def normalize_url(url: str) -> str:
    if not url:
        return ""
    u = url.strip().strip('"\' ')
    if not re.match(r"^https?://", u, re.IGNORECASE):
        u = "https://" + u
    m = re.match(r"^(https?://[^/]+?\.co)(/.*)?$", u, re.IGNORECASE)
    if m:
        return m.group(1)
    m2 = re.match(r"^(https?://[^/]+)(/.*)?$", u, re.IGNORECASE)
    if m2:
        return m2.group(1)
    return u

def _default_settings():
    return {
        "display": "",
        "color": "#01A2FF",
        "room": DEFAULT_ROOM,
        "pass": DEFAULT_PASS,
        "url": "",
        "key": "",
        "ui_layout": DEFAULT_LAYOUT,
        "btn_x": json.loads(json.dumps(BTN_X)),
        "btn_x_mode": DEFAULT_BTN_X_MODE,
    }

def load_settings():
    base = _default_settings()
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            base["display"] = d.get("display", "")
            base["color"] = d.get("color", "#01A2FF")
            base["room"] = d.get("room", DEFAULT_ROOM)
            base["pass"] = d.get("pass", DEFAULT_PASS)
            base["url"] = normalize_url(d.get("url", ""))
            base["key"] = d.get("key", "")
            base["ui_layout"] = d.get("ui_layout", DEFAULT_LAYOUT)
            m = d.get("btn_x_mode", DEFAULT_BTN_X_MODE)
            base["btn_x_mode"] = m if m in ("left", "right") else DEFAULT_BTN_X_MODE
            bx = d.get("btn_x")
            if isinstance(bx, dict):
                for mode in ("full", "win"):
                    if isinstance(bx.get(mode), dict):
                        for side in ("left", "right"):
                            v = bx[mode].get(side)
                            if isinstance(v, (int, float)):
                                base["btn_x"][mode][side] = int(v)
        except Exception:
            pass
    return base

def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

INSTRUCTION_TEXT = """Как получить свой URL и KEY для ChatRoblox

Чтобы чат заработал, нужно создать бесплатную базу данных на сайте Supabase. Это займёт пару минут. Делайте всё строго по пунктам:

Пункт 1. Регистрация и создание проекта

1. Перейдите на сайт supabase.com.
2. Нажмите зелёную кнопку Start your project и зарегистрируйтесь любым удобным способом (если аккаунт уже есть — просто войдите).
3. Нажмите кнопку + New organization.
4. Введите любое название (например, свой ник) и нажмите Create organization.
5. Подождите 10–30 секунд, пока загрузится следующая форма.
6. На строчке Database password придумайте и введите любой надёжный пароль в поле Type in a strong password (запоминать его не обязательно).
7. Нажмите зелёную кнопку Create new project и дождитесь создания проекта (около 1–2 минут).

Пункт 2. Получаем KEY

1. В самом низу левой боковой панели нажмите на Project Settings (иконка шестерёнки).
2. В появившемся меню слева выберите API Keys.
3. Найдите блок Publishable key и скопируйте ключ (он начинается с sb_publishable_...), нажав на кнопку копирования справа от поля.

Пункт 3. Получаем URL и запускаем чат

1. Снова откройте Project Settings (шестерёнка в левом нижнем углу).
2. В меню слева нажмите Data API.
3. Скопируйте ссылку под заголовком API URL с помощью кнопки справа (хвост /rest/v1/ в конце можно не удалять — программа обрежет его автоматически).
4. Вернитесь в окно настроек ChatRoblox, вставьте скопированные значения в поля URL и KEY и нажмите Сохранить.

Пункт 4. Как подключить чат друзей

Чтобы подключить чат друзей и ваш Key и URL — скиньте им эти значения, чтобы они подключились к вашему чату.

Если вам скинули скачать данную программу — попросите у друга URL и Key. Если ваш друг не знает, что скидывать — создайте ключ и URL сами и скиньте другу.
"""

def center_dialog_on_screen(dlg):
    screen = QApplication.primaryScreen()
    if screen is None:
        return
    geo = screen.availableGeometry()
    dlg.adjustSize()
    x = geo.x() + (geo.width() - dlg.width()) // 2
    y = geo.y() + (geo.height() - dlg.height()) // 2
    dlg.move(x, y)

class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Как сделать свой URL и KEY")
        self.setMinimumWidth(560)
        self.resize(560, 500)

        lay = QVBoxLayout(self)
        text = QTextEdit(self)
        text.setReadOnly(True)
        text.setPlainText(INSTRUCTION_TEXT)
        lay.addWidget(text)

        row = QHBoxLayout()
        btn_site = QPushButton("Перейти на сайт")
        btn_site.clicked.connect(self.open_site)
        btn_ok = QPushButton("Понятно")
        btn_ok.clicked.connect(self.accept)

        row.addWidget(btn_site)
        row.addStretch(1)
        row.addWidget(btn_ok)
        lay.addLayout(row)

    def open_site(self):
        try:
            webbrowser.open("https://supabase.com", new=2)
        except Exception:
            pass

class SettingsDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self._custom_color = settings.get("color", "#01A2FF")
        self.setWindowTitle("ChatRoblox — Настройки")
        self.setMinimumWidth(460)

        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.ed_nick = QLineEdit(settings.get("display", ""))
        self.cmb_color = QComboBox()
        self.cmb_color.addItems(list(ROBLOX_COLORS.keys()))
        cur = settings.get("color", "#01A2FF")
        matched = False
        for i, (_, v) in enumerate(ROBLOX_COLORS.items()):
            if v != "CUSTOM" and v.lower() == cur.lower():
                self.cmb_color.setCurrentIndex(i)
                matched = True
                break
        if not matched:
            self._custom_color = cur
            self.cmb_color.setCurrentIndex(self.cmb_color.count() - 1)
        self.cmb_color.currentIndexChanged.connect(self.on_color_changed)

        self.ed_room = QLineEdit(settings.get("room", DEFAULT_ROOM))
        self.ed_url = QLineEdit(settings.get("url", ""))
        self.ed_key = QLineEdit(settings.get("key", ""))

        form.addRow("Ник:", self.ed_nick)
        form.addRow("Цвет ника:", self.cmb_color)
        form.addRow("Адрес комнаты:", self.ed_room)
        form.addRow("URL:", self.ed_url)
        form.addRow("KEY:", self.ed_key)
        lay.addLayout(form)

        self.link = QLabel('<a href="help">Как сделать свой URL и KEY</a>', self)
        self.link.setOpenExternalLinks(False)
        self.link.linkActivated.connect(self.open_help)
        lay.addWidget(self.link)

        btns = QHBoxLayout()
        btn_ok = QPushButton("Сохранить")
        btn_ok.clicked.connect(self.on_save)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        lay.addLayout(btns)

    def on_color_changed(self, idx):
        if self.cmb_color.itemText(idx) == "Свой цвет (из палитры)...":
            col = QColorDialog.getColor(QColor(self._custom_color), self, "Выберите цвет")
            if col.isValid():
                self._custom_color = col.name()
            else:
                self._custom_color = self.settings.get("color", "#01A2FF")

    def open_help(self, _):
        dlg = HelpDialog(None)
        center_dialog_on_screen(dlg)
        dlg.exec()

    def on_save(self):
        nick = self.ed_nick.text().strip()
        if not nick:
            QMessageBox.warning(self, "ChatRoblox", "Введите ник")
            return
        color = ROBLOX_COLORS.get(self.cmb_color.currentText(), "#01A2FF")
        if color == "CUSTOM":
            color = self._custom_color
        self.settings["display"] = nick
        self.settings["color"] = color
        self.settings["room"] = self.ed_room.text().strip() or DEFAULT_ROOM
        self.settings["pass"] = DEFAULT_PASS
        self.settings["url"] = normalize_url(self.ed_url.text().strip())
        self.settings["key"] = self.ed_key.text().strip()
        self.accept()

def topic_from_room(room):
    return "ChatRoblox_" + hashlib.sha256(("ChatRoblox_room::" + room).encode()).hexdigest()[:24]

def key_from_pass(pw):
    return hashlib.sha256(("ChatRoblox_key::" + pw).encode()).digest()

def _keystream(key, nonce, length):
    out = bytearray()
    counter = 0
    while len(out) < length:
        out.extend(hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest())
        counter += 1
    return bytes(out[:length])

def encrypt_payload(obj, key):
    raw = json.dumps(obj, ensure_ascii=False).encode()
    nonce = os.urandom(12)
    ks = _keystream(key, nonce, len(raw))
    ct = bytes(a ^ b for a, b in zip(raw, ks))
    mac = hmac.new(key, nonce + ct, hashlib.sha256).digest()
    return base64.b64encode(nonce + ct + mac).decode()

def decrypt_payload(b64, key):
    try:
        blob = base64.b64decode(b64)
        nonce, ct, mac = blob[:12], blob[12:-32], blob[-32:]
        exp = hmac.new(key, nonce + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(mac, exp):
            return None
        ks = _keystream(key, nonce, len(ct))
        return json.loads(bytes(a ^ b for a, b in zip(ct, ks)).decode())
    except Exception:
        return None

class Bridge(QObject):
    msg = pyqtSignal(str, str, str, str)
    slash = pyqtSignal()

class ChatIconBtn(QPushButton):
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.setBrush(QColor(52, 55, 64, 240) if self.underMouse() else QColor(28, 30, 36, 235))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, w, h)
        p.setBrush(QColor(255, 255, 255, 240))
        bw, bh = w * 0.48, h * 0.38
        bx, by = (w - bw) / 2, (h - bh) / 2 - h * 0.03
        p.drawRoundedRect(QRectF(bx, by, bw, bh), w * 0.09, w * 0.09)
        tail = QPolygonF([
            QPointF(bx + bw * 0.20, by + bh - 0.5),
            QPointF(bx + bw * 0.44, by + bh - 0.5),
            QPointF(bx + bw * 0.16, by + bh + h * 0.09)
        ])
        p.drawPolygon(tail)
        p.setBrush(QColor(28, 30, 36, 255))
        r = max(1.2, w * 0.033)
        cy = by + bh / 2
        for dx in (-0.23, 0.0, 0.23):
            p.drawEllipse(QPointF(w / 2 + bw * dx, cy), r, r)

class BackdropWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor(18, 18, 22, 215))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(self.rect(), 10, 10)

# ===================== Подсказки (из 1.0.1-preview) =====================
COMMANDS = [("/clear", "/clear"), ("/help", "/help")]

class CommandPopup(QWidget):
    chosen = pyqtSignal(str)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._items = []
        self._selected = 0
        self._scales = []
        self._target_scales = []
        self._anim_timer = QTimer(self); self._anim_timer.timeout.connect(self._anim_step)
        self._opacity = QGraphicsOpacityEffect(self); self._opacity.setOpacity(1.0)
        self.setGraphicsEffect(self._opacity)
        self._anchor_widget = None
        self._prefer_bottom = True
        self._hover_row = -1
        self.setMouseTracking(True)
        self.hide()
    def _base_row_h(self): return 28
    def _row_scale(self, row, cur): return 1.0 if row == cur else 0.7
    def _rebuild_scales(self):
        n = len(self._items)
        self._target_scales = [self._row_scale(i, self._selected) for i in range(n)]
        if len(self._scales) != n: self._scales = list(self._target_scales)
        self._anim_timer.start(30)
    def _anim_step(self):
        done = True
        for i in range(len(self._scales)):
            cur = self._scales[i]; tgt = self._target_scales[i]
            if abs(cur - tgt) > 0.01:
                self._scales[i] = cur + (tgt - cur) * 0.25; done = False
            else:
                self._scales[i] = tgt
        self._relayout_rows(); self.update()
        if done: self._anim_timer.stop()
    def _total_height(self):
        total = 8
        for i in range(len(self._items)):
            s = self._scales[i] if i < len(self._scales) else 1.0
            total += max(16, int(round(self._base_row_h() * s)))
        return total
    def _relayout_rows(self):
        new_h = self._total_height()
        if self._anchor_widget is not None:
            self.setFixedHeight(new_h); self._reposition()
    def _reposition(self):
        if self._anchor_widget is None: return
        g_top = self._anchor_widget.mapToGlobal(QPoint(0, 0))
        g_bot = self._anchor_widget.mapToGlobal(QPoint(0, self._anchor_widget.height()))
        h = self.height()
        x = g_bot.x()
        y = g_bot.y() + 6 if self._prefer_bottom else g_top.y() - h - 6
        self.move(x, y)
    def show_items(self, items, anchor_widget, prefer_bottom=True):
        self._items = list(items)
        if not self._items: self.hide(); return
        self._selected = 0; self._anchor_widget = anchor_widget; self._prefer_bottom = prefer_bottom
        w = max(anchor_widget.width(), 240); self.setFixedWidth(w)
        self._scales = []; self._rebuild_scales(); self._relayout_rows()
        self._opacity.setOpacity(0.0)
        self.show(); self.raise_()
        self._fade = QPropertyAnimation(self._opacity, b"opacity", self)
        self._fade.setDuration(140); self._fade.setStartValue(0.0); self._fade.setEndValue(1.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic); self._fade.start()
        g_top = anchor_widget.mapToGlobal(QPoint(0, 0))
        g_bot = anchor_widget.mapToGlobal(QPoint(0, anchor_widget.height()))
        x = g_bot.x(); h = self.height()
        y = g_bot.y() + 6 if prefer_bottom else g_top.y() - h - 6
        self._slide = QPropertyAnimation(self, b"pos", self)
        self._slide.setDuration(140)
        self._slide.setStartValue(QPoint(x, y + (8 if prefer_bottom else -8)))
        self._slide.setEndValue(QPoint(x, y))
        self._slide.setEasingCurve(QEasingCurve.Type.OutCubic); self._slide.start()
    def move_selection(self, delta):
        if not self.isVisible() or not self._items: return
        self._selected = (self._selected + delta) % len(self._items)
        self._rebuild_scales(); self.update()
    def accept_current(self):
        if not self.isVisible() or not self._items: return None
        val = self._items[self._selected][1]; self.hide(); return val
    def _row_at(self, pos):
        y = 4
        for i in range(len(self._items)):
            s = self._scales[i] if i < len(self._scales) else 1.0
            h = max(16, int(round(self._base_row_h() * s)))
            if y <= pos.y() < y + h: return i
            y += h
        return -1
    def mouseMoveEvent(self, e):
        r = self._row_at(e.position().toPoint())
        if r != self._hover_row:
            self._hover_row = r
            if r >= 0 and r != self._selected:
                self._selected = r; self._rebuild_scales(); self.update()
        super().mouseMoveEvent(e)
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            r = self._row_at(e.position().toPoint())
            if r >= 0:
                self._selected = r; self.chosen.emit(self._items[r][1]); self.hide(); return
        super().mousePressEvent(e)
    def leaveEvent(self, e):
        self._hover_row = -1; super().leaveEvent(e)
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(30,32,38,250))
        p.drawRoundedRect(self.rect(), 10, 10)
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor("#3a3d46"), 1))
        p.drawRoundedRect(self.rect().adjusted(0,0,-1,-1), 10, 10)
        y = 4
        for i in range(len(self._items)):
            s = self._scales[i] if i < len(self._scales) else 1.0
            h = max(16, int(round(self._base_row_h() * s)))
            row_rect = QRectF(4, y, self.width()-8, h)
            if i == self._selected:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(1,162,255,70))
                p.drawRoundedRect(row_rect, 6, 6)
            elif i == self._hover_row:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(1,162,255,40))
                p.drawRoundedRect(row_rect, 6, 6)
            f = QFont("Segoe UI"); px = max(8, int(round(12 * s)))
            f.setPixelSize(px)
            f.setWeight(QFont.Weight.Bold if i == self._selected else QFont.Weight.DemiBold)
            p.setFont(f); p.setPen(QColor("#ffffff"))
            p.drawText(row_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, "  " + self._items[i][0])
            y += h
        p.end()

class ChatWin(QWidget):
    HIDE_INPUT_DURATION = 800
    HIDE_MSGS_DURATION = 1000

    def __init__(self, on_send, on_act, on_return_focus):
        super().__init__()
        self.on_send = on_send
        self.on_act = on_act
        self.on_return_focus = on_return_focus
        self.ghost = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.backdrop = BackdropWidget(self)
        self.backdrop.lower()

        self.box = QTextEdit(readOnly=True)
        self.box.setParent(self)
        self.inp = QLineEdit(placeholderText="To chat click here or press / key")
        self.inp.setParent(self)
        self.inp.returnPressed.connect(self.send)
        self.inp.textEdited.connect(lambda _: self.on_act())

        self.box.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.backdrop.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._eff_box = QGraphicsOpacityEffect(self.box)
        self._eff_box.setOpacity(1.0)
        self.box.setGraphicsEffect(self._eff_box)

        self._eff_backdrop = QGraphicsOpacityEffect(self.backdrop)
        self._eff_backdrop.setOpacity(1.0)
        self.backdrop.setGraphicsEffect(self._eff_backdrop)

        self._eff_inp = QGraphicsOpacityEffect(self.inp)
        self._eff_inp.setOpacity(1.0)
        self.inp.setGraphicsEffect(self._eff_inp)

        self._anim_box = QPropertyAnimation(self._eff_box, b"opacity", self)
        self._anim_box.setDuration(self.HIDE_MSGS_DURATION)
        self._anim_box.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self._anim_backdrop = QPropertyAnimation(self._eff_backdrop, b"opacity", self)
        self._anim_backdrop.setDuration(self.HIDE_INPUT_DURATION)
        self._anim_backdrop.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self._anim_inp = QPropertyAnimation(self._eff_inp, b"opacity", self)
        self._anim_inp.setDuration(self.HIDE_INPUT_DURATION)
        self._anim_inp.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self.box.setStyleSheet(
            "QTextEdit{background:transparent;color:#fff;"
            "padding:8px;font:13px 'Segoe UI';border:none}"
            "QScrollBar:vertical{width:0}"
        )
        self.inp.setStyleSheet(
            "QLineEdit{background:rgba(18,18,22,235);color:#fff;border-radius:8px;"
            "padding:0 12px;font:13px 'Segoe UI';border:none}"
        )

    def enterEvent(self, e):
        self.on_act()
        super().enterEvent(e)

    def mousePressEvent(self, e):
        self.on_act()

    def _animate_to(self, anim, effect, value):
        anim.stop()
        anim.setStartValue(effect.opacity())
        anim.setEndValue(value)
        anim.start()

    def _set_instant(self, anim, effect, value):
        anim.stop()
        effect.setOpacity(value)

    def hide_input(self):
        self._animate_to(self._anim_inp, self._eff_inp, 0.0)
        self._animate_to(self._anim_backdrop, self._eff_backdrop, 0.0)

    def show_input(self):
        self._animate_to(self._anim_inp, self._eff_inp, 1.0)
        self._animate_to(self._anim_backdrop, self._eff_backdrop, 1.0)

    def show_input_instant(self):
        self._set_instant(self._anim_inp, self._eff_inp, 1.0)
        self._set_instant(self._anim_backdrop, self._eff_backdrop, 1.0)

    def hide_msgs(self):
        self._animate_to(self._anim_box, self._eff_box, 0.0)

    def show_msgs(self):
        self._animate_to(self._anim_box, self._eff_box, 1.0)

    def show_msgs_instant(self):
        self._set_instant(self._anim_box, self._eff_box, 1.0)

    def show_all_instant(self):
        self.show_input_instant()
        self.show_msgs_instant()

    def set_ghost(self, g):
        if self.ghost == g:
            return
        self.ghost = g
        self.setWindowFlag(Qt.WindowType.WindowTransparentForInput, g)
        if self.isVisible():
            self.show()

    def apply_geoms(self, box_abs, inp_abs):
        bx, by, bw, bh = box_abs
        ix, iy, iw, ih = inp_abs
        min_x = min(bx, ix)
        min_y = min(by, iy)
        max_x = max(bx + bw, ix + iw)
        max_y = max(by + bh, iy + ih)
        rel_bx = int(round(bx - min_x))
        rel_by = int(round(by - min_y))
        rel_bw = int(round(bw))
        rel_bh = int(round(bh))
        self.backdrop.setGeometry(rel_bx, rel_by, rel_bw, rel_bh)
        self.box.setGeometry(rel_bx, rel_by, rel_bw, rel_bh)
        self.inp.setGeometry(int(round(ix - min_x)), int(round(iy - min_y)), int(round(iw)), int(round(ih)))
        self.backdrop.lower()
        return (int(round(min_x)), int(round(min_y)),
                int(round(max_x - min_x)), int(round(max_y - min_y)))

    def send(self):
        self.on_act()
        t = self.inp.text().strip()
        if t:
            self.on_send(t)
            self.inp.clear()
        self.on_return_focus()

class Overlay(QWidget):
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.display = settings.get("display", "user")
        self.color = settings.get("color", "#01A2FF")
        self.room = settings.get("room", DEFAULT_ROOM)
        self.password = settings.get("pass", DEFAULT_PASS)
        self.url = normalize_url(settings.get("url", ""))
        self.key = settings.get("key", "")
        self.topic = topic_from_room(self.room)
        self.keyb = key_from_pass(self.password)
        self.open = True
        self.geom = None
        self.act_t = time.time()
        self.pid = os.getpid()
        self.seen = deque(maxlen=500)
        self.seen_map = {}
        self.enabled = True
        self.ui_layout = settings.get("ui_layout", DEFAULT_LAYOUT)
        self.btn_x = settings.get("btn_x", json.loads(json.dumps(BTN_X)))
        self.btn_x_mode = settings.get("btn_x_mode", DEFAULT_BTN_X_MODE)
        self.btn_y = settings.get("btn_y", DEFAULT_BTN_Y)
        self.btn_size = settings.get("btn_size", DEFAULT_BTN_SIZE)

        self.out_q = deque()
        self.q_lock = threading.Lock()
        self.ws_ready = threading.Event()
        self.ws_stop = threading.Event()
        self.ws_loop = None
        self.ws_thread = None
        self.ws = None
        self._ws_queue = None
        self._start_ws()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.btn = ChatIconBtn(self)
        self.btn.clicked.connect(self.toggle)
        self.chat = ChatWin(self.pub, self.wake, self.focus_roblox)
        self.br = Bridge()
        self.br.msg.connect(self.append_msg)
        self.br.slash.connect(self.on_slash)

        # --- подсказки ---
        self.cmd_popup = CommandPopup(self)
        self.cmd_popup.chosen.connect(self._apply_popup_choice)
        self.chat.inp.textEdited.connect(self._update_cmd_popup)
        self.chat.inp.installEventFilter(self)

        app_icon = build_app_icon()
        self.setWindowIcon(app_icon)
        self.tray = QSystemTrayIcon(app_icon, self)
        self.tray_menu = QMenu()
        self.act_toggle = QAction("Выключить чат", self)
        self.act_toggle.triggered.connect(self.toggle_enabled)
        self.tray_menu.addAction(self.act_toggle)
        self.tray_menu.addAction("Сменить ник, цвет или комнату", self.open_settings)
        self.tray_menu.addSeparator()

        self.pos_menu = QMenu("Позиция чата", self)
        self.act_left = QAction("Левее", self)
        self.act_right = QAction("Правее", self)
        self.act_left.setCheckable(True)
        self.act_right.setCheckable(True)
        self.act_left.triggered.connect(lambda: self.set_btn_x_mode("left"))
        self.act_right.triggered.connect(lambda: self.set_btn_x_mode("right"))
        self.pos_menu.addAction(self.act_left)
        self.pos_menu.addAction(self.act_right)
        self.tray_menu.addMenu(self.pos_menu)

        self.tray_menu.addSeparator()
        self.tray_menu.addAction("Выход", QApplication.quit)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.show()
        self._update_pos_checks()

        self._win_event_cb = WinEventProcType(self._on_win_event)
        self._hook = user32.SetWinEventHook(
            EVENT_OBJECT_LOCATIONCHANGE, EVENT_OBJECT_LOCATIONCHANGE,
            0, self._win_event_cb, 0, 0, WINEVENT_OUTOFCONTEXT
        )
        self._install_slash_hook()

        self.t = QTimer(self, timeout=self.tick)
        self.t.start(16)

        self.flush_t = QTimer(self, timeout=self.flush_out)
        self.flush_t.start(100)

        self._timer_hide_input = QTimer(self)
        self._timer_hide_input.setSingleShot(True)
        self._timer_hide_input.timeout.connect(self._on_hide_input_timeout)

        self._timer_hide_msgs = QTimer(self)
        self._timer_hide_msgs.setSingleShot(True)
        self._timer_hide_msgs.timeout.connect(self._on_hide_msgs_timeout)

        self._chat_focused = False
        self._chat_hovered = False

    # ---------- подсказки ----------
    def _update_cmd_popup(self, text):
        if not self.chat.inp.hasFocus():
            self.cmd_popup.hide()
            return
        t = text
        if not t.startswith("/"):
            self.cmd_popup.hide()
            return
        if " " in t:
            self.cmd_popup.hide()
            return
        items = [(c, c) for c, _ in COMMANDS if c.startswith(t.lower())]
        if items:
            self.cmd_popup.show_items(items, self.chat)
        else:
            self.cmd_popup.hide()

    def _apply_popup_choice(self, val):
        self.chat.inp.setText(val)
        self.chat.inp.setCursorPosition(len(val))
        self.chat.inp.setFocus()
        self.cmd_popup.hide()

    def eventFilter(self, obj, ev):
        if obj is self.chat.inp and self.cmd_popup.isVisible():
            if ev.type() == ev.Type.KeyPress:
                k = ev.key()
                if k == Qt.Key.Key_Down:
                    self.cmd_popup.move_selection(1)
                    return True
                if k == Qt.Key.Key_Up:
                    self.cmd_popup.move_selection(-1)
                    return True
                if k in (Qt.Key.Key_Tab, Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    val = self.cmd_popup.accept_current()
                    if val:
                        self._apply_popup_choice(val)
                        return True
                if k == Qt.Key.Key_Escape:
                    self.cmd_popup.hide()
                    return True
        return super().eventFilter(obj, ev)

    def _handle_command(self, t):
        low = t.strip().lower()
        if low == "/clear":
            self.chat.box.clear()
            self.seen.clear()
            self.seen_map.clear()
            return True
        if low == "/help":
            self._append_system("Доступные команды:")
            for c, _ in COMMANDS:
                self._append_system(f"  {c}", "#9ad1ff")
            return True
        return False

    def _append_system(self, text: str, color="#8a8f98"):
        esc = html.escape(text)
        self.chat.box.append(
            f'<span style="color:{color};font-style:italic;">{esc}</span>'
        )
        self.chat.box.moveCursor(QTextCursor.MoveOperation.End)
        self.chat.box.ensureCursorVisible()
        if not self._chat_focused and not self._chat_hovered:
            self._timer_hide_msgs.start(30000)
        self.chat.show_msgs()

    def _update_pos_checks(self):
        self.act_left.setChecked(self.btn_x_mode == "left")
        self.act_right.setChecked(self.btn_x_mode == "right")

    def set_btn_x_mode(self, mode: str):
        if mode not in ("left", "right"):
            return
        self.btn_x_mode = mode
        self.settings["btn_x_mode"] = mode
        save_settings(self.settings)
        self._update_pos_checks()
        self.apply_btn_x_now()

    def _current_btn_x(self, is_fullscreen: bool):
        mode = "full" if is_fullscreen else "win"
        side = self.btn_x_mode if self.btn_x_mode in ("left", "right") else "right"
        return int(self.btn_x.get(mode, {}).get(side, BTN_X[mode][side]))

    def apply_btn_x_now(self):
        if not self.geom:
            return
        cx, cy, cw, ch, fs, dpi = self.geom
        bx = self._current_btn_x(fs)
        target_bx = int(round(cx + bx * dpi))
        target_by = int(round(cy + self.btn_y * dpi))
        bs = int(round(self.btn_size * dpi))
        self.setGeometry(target_bx, target_by, bs, bs)
        self.btn.setGeometry(0, 0, bs, bs)

    def open_settings(self):
        dlg = SettingsDialog(self.settings, None)
        center_dialog_on_screen(dlg)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.apply_settings()
            save_settings(self.settings)

    def apply_settings(self):
        self.display = self.settings.get("display", self.display)
        self.color = self.settings.get("color", self.color)
        self.room = self.settings.get("room", self.room)
        self.password = self.settings.get("pass", self.password)
        self.url = normalize_url(self.settings.get("url", self.url))
        self.key = self.settings.get("key", self.key)
        new_topic = topic_from_room(self.room)
        self.keyb = key_from_pass(self.password)
        if new_topic != self.topic:
            self.topic = new_topic
            with self.q_lock:
                self.out_q.clear()
            self.chat.box.clear()
            self.seen.clear()
            self.seen_map.clear()
        self._ws_restart()

    def _ws_url(self):
        url = normalize_url(self.url)
        if not url or not self.key:
            return None
        host = url.replace("https://", "").replace("http://", "").strip("/")
        return f"wss://{host}/realtime/v1/websocket?apikey={self.key}&vsn=1.0.0"

    def _start_ws(self):
        self.ws_ready.clear()
        self.ws_stop.clear()
        self.ws_thread = threading.Thread(target=self._ws_loop_thread, daemon=True)
        self.ws_thread.start()

    def _ws_loop_thread(self):
        loop = None
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self.ws_loop = loop
            loop.run_until_complete(self._ws_main())
        except Exception as e:
            print("WS LOOP ERR:", repr(e))
        finally:
            try:
                if loop:
                    loop.close()
            except Exception:
                pass

    async def _ws_main(self):
        q = asyncio.Queue(maxsize=500)
        self._ws_queue = q
        while not self.ws_stop.is_set():
            url = self._ws_url()
            if not url:
                await asyncio.sleep(1.0)
                continue
            try:
                async with websockets.connect(url, ping_interval=20, ping_timeout=10) as ws:
                    self.ws = ws
                    topic = "realtime:" + self.topic
                    ref = 1
                    await ws.send(json.dumps({
                        "topic": topic, "event": "phx_join",
                        "payload": {"config": {"broadcast": {"ack": False, "self": False}}},
                        "ref": str(ref)
                    }))
                    ref += 1
                    self.ws_ready.set()
                    print("[WS ONLINE]", topic)

                    async def heartbeat():
                        nonlocal ref
                        while True:
                            await asyncio.sleep(25)
                            await ws.send(json.dumps({
                                "topic": "phoenix", "event": "heartbeat",
                                "payload": {}, "ref": str(ref)
                            }))
                            ref += 1

                    async def sender():
                        nonlocal ref
                        while True:
                            enc = await q.get()
                            await ws.send(json.dumps({
                                "topic": topic, "event": "broadcast",
                                "payload": {"type": "broadcast", "event": "msg",
                                            "payload": {"content": enc}},
                                "ref": str(ref)
                            }))
                            ref += 1
                            q.task_done()
                            await asyncio.sleep(0.03)

                    async def receiver():
                        async for raw in ws:
                            m = json.loads(raw)
                            if m.get("event") == "broadcast":
                                c = m.get("payload", {}).get("payload", {}).get("content", "")
                                d = decrypt_payload(c, self.keyb)
                                if d and d.get("user") != self.display:
                                    self.br.msg.emit(
                                        d.get("id", uuid.uuid4().hex),
                                        d.get("user", "?"),
                                        d.get("text", ""),
                                        d.get("color", "#01A2FF")
                                    )

                    tasks = [asyncio.create_task(x()) for x in (heartbeat, sender, receiver)]
                    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
                    for t in pending:
                        t.cancel()
                    for t in pending:
                        try:
                            await t
                        except Exception:
                            pass
            except Exception as e:
                print("[WS RECONNECT]", repr(e))
                self.ws_ready.clear()
                await asyncio.sleep(1.5)
            finally:
                self.ws = None

    def _ws_restart(self):
        self.ws_stop.set()
        self.ws_ready.clear()
        ws = self.ws
        loop = self.ws_loop
        if ws is not None and loop is not None:
            try:
                async def _close():
                    try:
                        await ws.close()
                    except Exception:
                        pass
                asyncio.run_coroutine_threadsafe(_close(), loop).result(timeout=1.0)
            except Exception:
                pass
        if loop:
            try:
                loop.call_soon_threadsafe(loop.stop)
            except Exception:
                pass
        if self.ws_thread:
            self.ws_thread.join(timeout=3)
        self._ws_queue = None
        self.ws = None
        self._start_ws()

    def flush_out(self):
        if not self.out_q or not self.ws_ready.is_set():
            return
        loop = self.ws_loop
        if not loop or not loop.is_running():
            return
        q = self._ws_queue
        if q is None:
            return
        while True:
            with self.q_lock:
                if not self.out_q:
                    break
                payload = self.out_q.popleft()
            try:
                fut = asyncio.run_coroutine_threadsafe(q.put(payload), loop)
                fut.add_done_callback(lambda f, p=payload: self._on_put_failed(f, p))
            except Exception:
                with self.q_lock:
                    self.out_q.appendleft(payload)
                break

    def _on_put_failed(self, fut, payload):
        try:
            if fut.exception() is not None:
                with self.q_lock:
                    self.out_q.appendleft(payload)
        except Exception:
            pass

    def _install_slash_hook(self):
        self._ll_hook_proc = ctypes.WINFUNCTYPE(
            ctypes.c_longlong, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p
        )(self._ll_keyboard_proc)
        self._ll_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._ll_hook_proc, None, 0)

    def _ll_keyboard_proc(self, nCode, wParam, lParam):
        try:
            if nCode == 0 and wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                kbd = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if kbd.vkCode == VK_OEM_2 or kbd.scanCode == 53:
                    fg = win32gui.GetForegroundWindow()
                    if fg and win32gui.IsWindowVisible(fg):
                        fg_title = win32gui.GetWindowText(fg)
                        fg_pid = win32process.GetWindowThreadProcessId(fg)[1]
                        if fg_title == "Roblox":
                            self.br.slash.emit()
                            return 1
                        if fg_pid == self.pid:
                            try:
                                chat_hwnd = int(self.chat.winId())
                            except Exception:
                                chat_hwnd = 0
                            if fg == chat_hwnd:
                                return user32.CallNextHookEx(None, nCode, wParam, lParam)
                            self._return_to_roblox()
                            return 1
        except Exception:
            pass
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    def _return_to_roblox(self):
        self.chat.hide()
        self.cmd_popup.hide()
        self.open = False
        hw = win32gui.FindWindow(None, "Roblox")
        if hw:
            force_focus(hw)

    def _get_chat_geoms(self, cx, cy, cw, ch, dpi):
        scale_w = cw / 1600.0
        scale_h = ch / 900.0
        box, inp = DEFAULT_BOX_GEOM, DEFAULT_INP_GEOM
        bw = box["w"] * dpi * scale_w
        bh = box["h"] * dpi * scale_h
        iw = inp["w"] * dpi * scale_w
        ih = inp["h"] * dpi
        box_abs = (cx + box["x"] * dpi, cy + box["y"] * dpi, bw, bh)
        inp_y = box_abs[1] + box_abs[3] + (10 * dpi)
        inp_abs = (cx + inp["x"] * dpi, inp_y, iw, ih)
        return box_abs, inp_abs

    def _on_win_event(self, hWinEventHook, event, hwnd, idObject, idChild, dwEventThread, dwmsEventTime):
        if idObject == 0 and hwnd and win32gui.GetWindowText(hwnd) == "Roblox":
            self.update_position(hwnd)

    def toggle_enabled(self):
        self.enabled = not self.enabled
        self.act_toggle.setText("Выключить чат" if self.enabled else "Включить чат")
        if not self.enabled:
            self.hide()
            self.chat.hide()
            self.cmd_popup.hide()
        else:
            if self.open:
                self.chat.show()
            self.geom = None
            self.tick()

    def append_msg(self, mid, u, t, color="#01A2FF"):
        prev = self.seen_map.get(mid)
        if prev is not None:
            if prev == (u, t, color):
                return
            u_disp = f"{u} ⚠"
        else:
            u_disp = u
        self.seen_map[mid] = (u, t, color)
        self.seen.append(mid)
        while len(self.seen_map) > 500:
            old = self.seen.popleft()
            self.seen_map.pop(old, None)

        esc_u = html.escape(u_disp)
        esc_t = html.escape(t)
        c = html.escape(color or "#01A2FF")
        self.chat.box.append(
            f'<span style="color:{c};font-weight:700;">{esc_u}</span>: '
            f'<span style="color:#fff;">{esc_t}</span>'
        )
        self.chat.box.moveCursor(QTextCursor.MoveOperation.End)
        self.chat.box.ensureCursorVisible()
        if not self._chat_focused and not self._chat_hovered:
            self._timer_hide_msgs.start(30000)
            self._timer_hide_input.start(3500)
        self.chat.show_msgs()

    def pub(self, t):
        if t.startswith("/"):
            if self._handle_command(t):
                return
        mid = uuid.uuid4().hex
        payload = encrypt_payload(
            {"id": mid, "user": self.display, "text": t, "color": self.color},
            self.keyb
        )
        self.append_msg(mid, self.display, t, self.color)
        with self.q_lock:
            self.out_q.append(payload)
        self.flush_out()

    def focus_roblox(self):
        hw = win32gui.FindWindow(None, "Roblox")
        if hw:
            force_focus(hw)

    def wake(self):
        self.act_t = time.time()

    def _on_hide_input_timeout(self):
        if self._chat_focused or self._chat_hovered:
            return
        self.chat.hide_input()

    def _on_hide_msgs_timeout(self):
        if self._chat_focused or self._chat_hovered:
            return
        self.chat.hide_msgs()

    def _reset_focus_timers(self):
        self._timer_hide_input.stop()
        self._timer_hide_msgs.stop()

    def _start_focus_timers(self):
        self._timer_hide_input.start(3500)
        self._timer_hide_msgs.start(30000)

    def _chat_has_focus(self):
        fg = win32gui.GetForegroundWindow()
        if not fg:
            return False
        try:
            chat_hwnd = int(self.chat.winId())
        except Exception:
            return False
        return fg == chat_hwnd

    def _cursor_over_chat(self):
        if not self.chat.isVisible():
            return False
        try:
            cx, cy = win32api.GetCursorPos()
            l, t, r, b = win32gui.GetWindowRect(int(self.chat.winId()))
            return l <= cx <= r and t <= cy <= b
        except Exception:
            return False

    def on_slash(self):
        if not self.enabled:
            return
        self.open = True
        self.wake()
        self.chat.show()
        self.geom = None
        hw = win32gui.FindWindow(None, "Roblox")
        if hw:
            self.update_position(hw)
        self.sync(force=True)
        try:
            force_focus(int(self.chat.winId()))
            self.chat.inp.setFocus(Qt.FocusReason.ShortcutFocusReason)
        except Exception:
            pass
        self._chat_focused = True
        self._reset_focus_timers()
        self.chat.show_all_instant()

    def toggle(self):
        if not self.enabled:
            return
        if self.open:
            self._return_to_roblox()
        else:
            self.on_slash()

    def focused(self):
        fg = win32gui.GetForegroundWindow()
        if not fg:
            return False
        try:
            fg_pid = win32process.GetWindowThreadProcessId(fg)[1]
        except Exception:
            fg_pid = 0
        if fg_pid == self.pid:
            try:
                if fg == int(self.chat.winId()) or fg == int(self.winId()):
                    return True
            except Exception:
                pass
            return False
        return win32gui.GetWindowText(fg) == "Roblox"

    def update_position(self, hw):
        if not self.enabled or not hw:
            return
        try:
            l, t, r, b = win32gui.GetClientRect(hw)
            sx, sy = win32gui.ClientToScreen(hw, (0, 0))
            cw, ch = r - l, b - t
            if cw <= 0 or ch <= 0:
                return
            fs = is_roblox_fullscreen(hw, cw, ch)
            dpi = get_window_dpi_scale(hw)
            g = (sx, sy, cw, ch, fs, dpi)
            if g == self.geom:
                return
            old = (self.geom[2], self.geom[3], self.geom[4], self.geom[5]) if self.geom else None
            self.geom = g
            self.sync(size_changed=(old != (cw, ch, fs, dpi)))
        except Exception:
            pass

    def tick(self):
        if not self.enabled:
            return
        hw = win32gui.FindWindow(None, "Roblox")
        if not hw or not win32gui.IsWindowVisible(hw) or win32gui.IsIconic(hw) or not self.focused():
            if self.isVisible():
                self.hide()
                self.chat.hide()
                self.cmd_popup.hide()
            return
        if not self.isVisible():
            self.show()
            if self.open:
                self.chat.show()
                self.geom = None
        self.update_position(hw)

        now_focused = self._chat_has_focus()
        now_hovered = self._cursor_over_chat()

        if now_focused != self._chat_focused:
            self._chat_focused = now_focused
            if now_focused:
                self._reset_focus_timers()
                self.chat.show_all_instant()
            else:
                if now_hovered:
                    self._reset_focus_timers()
                    self.chat.show_input()
                    self.chat.show_msgs()
                else:
                    self._start_focus_timers()
                    self.cmd_popup.hide()

        if now_hovered != self._chat_hovered:
            self._chat_hovered = now_hovered
            if now_hovered:
                if not self._chat_focused:
                    self._reset_focus_timers()
                    self.chat.show_input()
                    self.chat.show_msgs()
            else:
                if not self._chat_focused:
                    self._start_focus_timers()

        if not self.chat.inp.hasFocus():
            self.cmd_popup.hide()

    def sync(self, force=False, size_changed=False):
        if not self.geom:
            return
        cx, cy, cw, ch, fs, dpi = self.geom
        bx = self._current_btn_x(fs)
        target_bx = int(round(cx + bx * dpi))
        target_by = int(round(cy + self.btn_y * dpi))
        bs = int(round(self.btn_size * dpi))
        box_abs, inp_abs = self._get_chat_geoms(cx, cy, cw, ch, dpi)
        chat_win_geom = self.chat.apply_geoms(box_abs, inp_abs)
        if size_changed or force:
            self.setGeometry(target_bx, target_by, bs, bs)
            self.btn.setGeometry(0, 0, bs, bs)
            if self.open or force:
                self.chat.setGeometry(*chat_win_geom)
        else:
            flags = SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE
            user32.SetWindowPos(int(self.winId()), 0, target_bx, target_by, 0, 0, flags)
            if self.open:
                user32.SetWindowPos(
                    int(self.chat.winId()), 0,
                    chat_win_geom[0], chat_win_geom[1], 0, 0, flags
                )

def force_focus(hwnd):
    if not hwnd:
        return
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return
    fg_tid = user32.GetWindowThreadProcessId(fg, None)
    cur_tid = kernel32.GetCurrentThreadId()
    target_tid = user32.GetWindowThreadProcessId(hwnd, None)
    if fg_tid != cur_tid:
        user32.AttachThreadInput(cur_tid, fg_tid, True)
    if target_tid != cur_tid and target_tid != fg_tid:
        user32.AttachThreadInput(cur_tid, target_tid, True)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.SetFocus(hwnd)
    if fg_tid != cur_tid:
        user32.AttachThreadInput(cur_tid, fg_tid, False)
    if target_tid != cur_tid and target_tid != fg_tid:
        user32.AttachThreadInput(cur_tid, target_tid, False)

def is_roblox_fullscreen(hwnd, client_w, client_h):
    try:
        mon = win32api.MonitorFromWindow(hwnd, 2)
        rect = win32api.GetMonitorInfo(mon)["Monitor"]
        return (
            abs(client_w - (rect[2] - rect[0])) <= 2
            and abs(client_h - (rect[3] - rect[1])) <= 2
        )
    except Exception:
        return False

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    app_icon = build_app_icon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    st = load_settings()
    if not st.get("display"):
        dlg = SettingsDialog(st, None)
        center_dialog_on_screen(dlg)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            sys.exit(0)
        save_settings(st)

    ov = Overlay(st)
    ov.show()
    sys.exit(app.exec())
