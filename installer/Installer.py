import os, sys, shutil, time, ctypes, subprocess
from ctypes import wintypes
from PyQt6.QtCore import QThread, pyqtSignal, QEasingCurve, QPropertyAnimation
from PyQt6.QtGui import QColor, QIcon
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget, QFileDialog
from qfluentwidgets import (
    PrimaryPushButton, PushButton, TitleLabel, SubtitleLabel,
    BodyLabel, CaptionLabel, LineEdit, TextEdit, CheckBox, ProgressBar,
    setTheme, Theme
)
from qframelesswindow import FramelessWindow, StandardTitleBar

# ---------- COM ярлыки ----------
ole32 = ctypes.windll.ole32
ole32.CoInitialize(None)

class GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]
    def __init__(self, s):
        super().__init__()
        parts = s.strip("{}").split("-")
        self.Data1 = int(parts[0], 16)
        self.Data2 = int(parts[1], 16)
        self.Data3 = int(parts[2], 16)
        tail = parts[3] + parts[4]
        for i in range(8):
            self.Data4[i] = int(tail[i*2:i*2+2], 16)

CLSID_ShellLink = GUID("{00021401-0000-0000-C000-000000000046}")
IID_IShellLinkW = GUID("{000214F9-0000-0000-C000-000000000046}")
IID_IPersistFile = GUID("{0000010b-0000-0000-C000-000000000046}")

def create_shortcut(lnk_path, target):
    try:
        os.makedirs(os.path.dirname(lnk_path), exist_ok=True)
        unk = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(ctypes.byref(CLSID_ShellLink), None, 1,
                                    ctypes.byref(IID_IShellLinkW), ctypes.byref(unk))
        if hr != 0 or not unk:
            return
        vtbl = ctypes.cast(unk, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, wintypes.LPCWSTR)(vtbl[20])(unk, target)
        ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, wintypes.LPCWSTR)(vtbl[9])(unk, os.path.dirname(target))
        ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_int)(vtbl[17])(unk, target, 0)
        QI = ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(vtbl[0])
        pf = ctypes.c_void_p()
        QI(unk, ctypes.byref(IID_IPersistFile), ctypes.byref(pf))
        if pf:
            pv = ctypes.cast(pf, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, wintypes.LPCWSTR, wintypes.BOOL)(pv[6])(pf, lnk_path, 1)
            ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(pv[2])(pf)
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])(unk)
    except Exception:
        pass

# ---------- Пути ----------
def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

APP_DIR = app_dir()
MEIPASS = getattr(sys, "_MEIPASS", APP_DIR)
SRC_EXE = os.path.join(MEIPASS, "ChatRoblox.exe")

DEFAULT_INSTALL = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Programs", "ChatRoblox")

DESKTOP = os.path.join(os.environ.get("USERPROFILE", os.path.expanduser("~")), "Desktop")
START_MENU = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")
AUTOSTART = os.path.join(START_MENU, "Startup")

# ---------- Worker ----------
class Worker(QThread):
    progress = pyqtSignal(int, str)
    done = pyqtSignal(bool, str)

    def __init__(self, mode, install_dir, desktop=True, autostart=True):
        super().__init__()
        self.mode = mode
        self.install_dir = install_dir
        self.desktop = desktop
        self.autostart = autostart

    def run(self):
        if self.mode == "install":
            self._install()
        else:
            self._uninstall()

    def _install(self):
        try:
            if not os.path.exists(SRC_EXE):
                self.done.emit(False, "ChatRoblox.exe не найден")
                return
            os.makedirs(self.install_dir, exist_ok=True)
            self.progress.emit(5, "Создание папки...")
            time.sleep(0.15)

            dst = os.path.join(self.install_dir, "ChatRoblox.exe")
            total = os.path.getsize(SRC_EXE)
            copied = 0
            with open(SRC_EXE, "rb") as fsrc, open(dst, "wb") as fdst:
                while True:
                    buf = fsrc.read(1024 * 256)
                    if not buf:
                        break
                    fdst.write(buf)
                    copied += len(buf)
                    pct = 5 + int(65 * copied / max(1, total))
                    self.progress.emit(pct, "Распаковка ChatRoblox.exe...")

            self.progress.emit(75, "Создание ярлыков...")
            time.sleep(0.15)

            if self.desktop:
                create_shortcut(os.path.join(DESKTOP, "ChatRoblox.lnk"), dst)
            create_shortcut(os.path.join(START_MENU, "ChatRoblox", "ChatRoblox.lnk"), dst)
            if self.autostart:
                create_shortcut(os.path.join(AUTOSTART, "ChatRoblox.lnk"), dst)

            self.progress.emit(100, "Установка завершена!")
            self.done.emit(True, "Установка завершена!")
        except Exception as e:
            self.done.emit(False, str(e))

    def _uninstall(self):
        try:
            self.progress.emit(10, "Удаление файлов...")
            time.sleep(0.15)
            if os.path.exists(self.install_dir):
                shutil.rmtree(self.install_dir, ignore_errors=True)
            self.progress.emit(50, "Удаление ярлыков...")
            for p in (
                os.path.join(DESKTOP, "ChatRoblox.lnk"),
                os.path.join(AUTOSTART, "ChatRoblox.lnk"),
                os.path.join(START_MENU, "ChatRoblox", "ChatRoblox.lnk"),
                os.path.join(START_MENU, "ChatRoblox"),
            ):
                try:
                    if os.path.isdir(p):
                        shutil.rmtree(p, ignore_errors=True)
                    elif os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass
            self.progress.emit(100, "Удаление завершено!")
            self.done.emit(True, "Удаление завершено!")
        except Exception as e:
            self.done.emit(False, str(e))


class InstallerWindow(FramelessWindow):
    def __init__(self):
        super().__init__()
        self.setTitleBar(StandardTitleBar(self))
        self.titleBar.raise_()
        self.setWindowTitle("Установка ChatRoblox")
        self.resize(620, 440)
        self.setFixedSize(620, 440)

        white = QColor(255, 255, 255)
        for btn in (self.titleBar.minBtn, self.titleBar.maxBtn, self.titleBar.closeBtn):
            btn.setNormalColor(white)
            btn.setHoverColor(white)
            btn.setPressedColor(white)
        self.titleBar.titleLabel.setStyleSheet("color: white; background: transparent; padding-left: 8px;")
        self.titleBar.maxBtn.hide()

        icon_path = os.path.join(MEIPASS, "icon.ico")
        if not os.path.exists(icon_path):
            icon_path = os.path.join(APP_DIR, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.installed = os.path.exists(os.path.join(DEFAULT_INSTALL, "ChatRoblox.exe"))
        self.worker = None
        self.install_dir = DEFAULT_INSTALL
        self.anim = None
        self._finish_mode = "install"

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(32, 48, 32, 24)
        self.main_layout.setSpacing(16)

        self.pages = QStackedWidget(self)
        self.pages.addWidget(self.create_welcome_page())
        self.pages.addWidget(self.create_hints_page())
        self.pages.addWidget(self.create_path_page())
        self.pages.addWidget(self.create_progress_page())
        self.pages.addWidget(self.create_finish_page())
        self.pages.addWidget(self.create_uninstall_start_page())
        self.main_layout.addWidget(self.pages)

        self.nav_layout = QHBoxLayout()
        self.nav_layout.setSpacing(10)

        self.step_label = CaptionLabel("Шаг 1 из 5", self)
        self.nav_layout.addWidget(self.step_label)
        self.nav_layout.addStretch(1)

        self.back_btn = PushButton("Назад", self)
        self.back_btn.setFixedWidth(95)
        self.back_btn.setEnabled(False)
        self.back_btn.clicked.connect(self.prev_page)

        self.next_btn = PrimaryPushButton("Далее", self)
        self.next_btn.setFixedWidth(95)
        self.next_btn.clicked.connect(self.next_page)

        self.cancel_btn = PushButton("Отмена", self)
        self.cancel_btn.setFixedWidth(95)
        self.cancel_btn.clicked.connect(self.close)

        self.nav_layout.addWidget(self.back_btn)
        self.nav_layout.addWidget(self.next_btn)
        self.nav_layout.addWidget(self.cancel_btn)
        self.main_layout.addLayout(self.nav_layout)

        if self.installed:
            # сразу страница удаления, без мастера
            self.pages.setCurrentIndex(5)
            self.step_label.setText("Удаление")
            self.back_btn.hide()
            self.cancel_btn.hide()
            self.next_btn.setText("Удалить")
            self.next_btn.setEnabled(True)
            self._wire_next(self.start_uninstall)
        else:
            self.update_controls()

    # ---------- Страницы ----------
    def create_welcome_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(12)

        title = TitleLabel("Добро пожаловать в мастер установки", page)
        desc = BodyLabel(
            "Этот мастер установит ChatRoblox на ваш компьютер.\n\n"
            "Перед началом рекомендуется закрыть все остальные приложения.",
            page
        )
        desc.setWordWrap(True)
        version_info = CaptionLabel("Версия сборки: 1.0.1 (x64) • Windows 10/11", page)

        layout.addWidget(title)
        layout.addWidget(desc)
        layout.addStretch(1)
        layout.addWidget(version_info)
        return page

    def create_hints_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(12)

        title = SubtitleLabel("Подсказки перед установкой", page)
        hints = TextEdit(page)
        hints.setReadOnly(True)
        hints.setPlainText(
            "• Будет создана папка установки и скопирован ChatRoblox.exe.\n"
            "• Будут созданы ярлыки: рабочий стол, меню «Пуск».\n"
            "• Будет добавлена автозагрузка ChatRoblox.\n"
            "• Установщик не регистрирует программу в системе.\n"
            "• При удалении будут удалены программа, ярлыки и автозагрузка."
        )
        layout.addWidget(title)
        layout.addWidget(hints)
        layout.addStretch(1)
        return page

    def create_path_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(12)

        title = SubtitleLabel("Выбор папки установки", page)
        sub = BodyLabel("Программа будет установлена в:", page)

        path_row = QHBoxLayout()
        self.path_input = LineEdit(page)
        self.path_input.setText(self.install_dir)
        browse_btn = PushButton("Обзор...", page)
        browse_btn.setFixedWidth(95)
        browse_btn.clicked.connect(self.browse_dir)
        path_row.addWidget(self.path_input)
        path_row.addWidget(browse_btn)

        self.desktop_cb = CheckBox("Создать ярлык на рабочем столе", page)
        self.desktop_cb.setChecked(True)
        self.autostart_cb = CheckBox("Запускать вместе с Windows", page)
        self.autostart_cb.setChecked(True)
        space_info = CaptionLabel("Требуется места на диске: ~40 МБ", page)

        layout.addWidget(title)
        layout.addWidget(sub)
        layout.addLayout(path_row)
        layout.addSpacing(8)
        layout.addWidget(self.desktop_cb)
        layout.addWidget(self.autostart_cb)
        layout.addStretch(1)
        layout.addWidget(space_info)
        return page

    def create_progress_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(14)

        self.progress_title = SubtitleLabel("Выполняется установка...", page)
        self.progress_status = BodyLabel("Подготовка...", page)
        self.progress_bar = ProgressBar(page)
        self.progress_bar.setValue(0)
        self.progress_details = CaptionLabel("Пожалуйста, подождите.", page)

        layout.addWidget(self.progress_title)
        layout.addSpacing(10)
        layout.addWidget(self.progress_status)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.progress_details)
        layout.addStretch(1)
        return page

    def create_finish_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(12)

        self.finish_title = TitleLabel("Установка завершена", page)
        self.finish_desc = BodyLabel(
            "Приложение успешно установлено.\nНажмите «Готово», чтобы закрыть мастер.",
            page
        )
        self.finish_desc.setWordWrap(True)
        self.launch_cb = CheckBox("Запустить ChatRoblox сейчас", page)
        self.launch_cb.setChecked(True)

        layout.addWidget(self.finish_title)
        layout.addWidget(self.finish_desc)
        layout.addSpacing(8)
        layout.addWidget(self.launch_cb)
        layout.addStretch(1)
        return page

    def create_uninstall_start_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(12)

        title = TitleLabel("Удаление ChatRoblox", page)
        desc = BodyLabel(
            "ChatRoblox уже установлен на этом компьютере.\n\n"
            "Нажмите «Удалить», чтобы удалить программу, ярлыки и автозагрузку.",
            page
        )
        desc.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(desc)
        layout.addStretch(1)
        return page

    # ---------- Анимация ----------
    def animate_page(self, new_index):
        old = self.pages.currentWidget()
        new = self.pages.widget(new_index)
        self.pages.setCurrentIndex(new_index)

        start = old.pos()
        new.move(start.x() + 40, start.y())
        self.anim = QPropertyAnimation(new, b"pos", self)
        self.anim.setDuration(180)
        self.anim.setStartValue(new.pos())
        self.anim.setEndValue(start)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.start()

    def animate_progress(self, pct):
        a = QPropertyAnimation(self.progress_bar, b"value", self)
        a.setDuration(150)
        a.setStartValue(self.progress_bar.value())
        a.setEndValue(pct)
        a.start()

    # ---------- Навигация ----------
    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Выберите папку")
        if d:
            self.path_input.setText(d)

    def _wire_next(self, fn):
        try:
            self.next_btn.clicked.disconnect()
        except Exception:
            pass
        self.next_btn.clicked.connect(fn)

    def next_page(self):
        idx = self.pages.currentIndex()
        if idx == 2:
            self.install_dir = self.path_input.text().strip() or DEFAULT_INSTALL
            self.start_install()
            return
        if idx < self.pages.count() - 1:
            self.animate_page(idx + 1)
            self.update_controls()
        else:
            self._finish_clicked()

    def _finish_clicked(self):
        if self._finish_mode == "install":
            if self.launch_cb.isVisible() and self.launch_cb.isChecked():
                dst = os.path.join(self.install_dir, "ChatRoblox.exe")
                if os.path.exists(dst):
                    try:
                        subprocess.Popen([dst], cwd=self.install_dir)
                    except Exception:
                        pass
        self.close()

    def prev_page(self):
        idx = self.pages.currentIndex()
        if idx > 0:
            self.animate_page(idx - 1)
            self.update_controls()

    def update_controls(self):
        idx = self.pages.currentIndex()
        total = self.pages.count() - 1  # мастер: 5 страниц (0..4), 6-я — старт удаления
        self.step_label.setText(f"Шаг {idx + 1} из {total}")
        self.back_btn.setEnabled(idx > 0 and idx != 3 and idx != total - 1)

        if idx == 2:
            self.next_btn.setText("Установить")
            self.next_btn.setEnabled(True)
        elif idx == total - 1:
            self.next_btn.setText("Готово")
            self.next_btn.setEnabled(True)
            self.back_btn.setEnabled(False)
            self.cancel_btn.setEnabled(False)
            self._wire_next(self._finish_clicked)
        elif idx == 3:
            self.next_btn.setEnabled(False)
        else:
            self.next_btn.setText("Далее")
            self.next_btn.setEnabled(True)
            self._wire_next(self.next_page)

    # ---------- Установка / удаление ----------
    def start_install(self):
        self._finish_mode = "install"
        self.animate_page(3)
        self.progress_title.setText("Выполняется установка...")
        self.progress_status.setText("Подготовка...")
        self.progress_bar.setValue(0)
        self.back_btn.setEnabled(False)
        self.next_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.step_label.setText("Шаг 4 из 5")

        self.worker = Worker("install", self.install_dir,
                             desktop=self.desktop_cb.isChecked(),
                             autostart=self.autostart_cb.isChecked())
        self.worker.progress.connect(self._on_progress)
        self.worker.done.connect(self._on_done)
        self.worker.start()

    def start_uninstall(self):
        self._finish_mode = "uninstall"
        self.animate_page(3)
        self.progress_title.setText("Удаление...")
        self.progress_status.setText("Удаление...")
        self.progress_bar.setValue(0)
        self.back_btn.setEnabled(False)
        self.next_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)

        self.worker = Worker("uninstall", DEFAULT_INSTALL)
        self.worker.progress.connect(self._on_progress)
        self.worker.done.connect(self._on_uninstall_done)
        self.worker.start()

    def _on_progress(self, pct, text):
        self.animate_progress(pct)
        self.progress_status.setText(text)

    def _on_done(self, ok, msgtext):
        if not ok:
            self.progress_status.setText("Ошибка")
            self.next_btn.setEnabled(True)
            self.next_btn.setText("Закрыть")
            self._wire_next(self.close)
            return
        self.animate_progress(100)
        self.progress_status.setText("Установка завершена!")
        self.animate_page(4)
        self.update_controls()
        self.next_btn.setEnabled(True)
        self.next_btn.setText("Готово")
        self.back_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.launch_cb.setVisible(True)
        self._wire_next(self._finish_clicked)

    def _on_uninstall_done(self, ok, msgtext):
        if ok:
            self.animate_progress(100)
            self.progress_status.setText("Удаление завершено!")
            self.finish_title.setText("Удаление завершено")
            self.finish_desc.setText("ChatRoblox удалён.\nНажмите «Готово», чтобы закрыть.")
            self.launch_cb.setVisible(False)
            self.animate_page(4)
            self.update_controls()
            self.next_btn.setEnabled(True)
            self.next_btn.setText("Готово")
            self.back_btn.setEnabled(False)
            self.cancel_btn.setEnabled(False)
            self._wire_next(self._finish_clicked)
        else:
            self.progress_status.setText("Ошибка")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    setTheme(Theme.DARK)
    window = InstallerWindow()
    window.show()
    sys.exit(app.exec())
