#!/usr/bin/python3
from i18n import tr

import os

if __name__ == "__main__" and os.geteuid() == 0:
    raise SystemExit("Run Synology Manager as a normal user, without sudo.")
import json
import re
import socket
import subprocess
import threading
import sys
import time
import credentials
import disk_usage
import config_store
import event_log
import caja_integration
import power
import device_order
from tray import TrayManager
from add_device import AddDeviceDialog

from pathlib import Path
from datetime import datetime

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import Gtk, GLib, Gdk, Gio


VERSION = "1.0.0-rc2"

CONFIG_DIR = (
    Path.home() / ".config" / "synology-manager"
)

CONFIG_FILE = CONFIG_DIR / "devices.json"

HELPER = "/usr/libexec/synology-manager-helper"


DEFAULT_DEVICES = []


def mount_path(device):
    return "/mnt/nas/" + device["name"]


def mount_info(device):
    target = mount_path(device)

    with open("/proc/self/mountinfo") as f:
        for line in f:
            left, right = line.rstrip().split(" - ", 1)

            if left.split()[4] == target:
                fs, source, *_ = right.split()
                source = re.sub(
                    r"\\([0-7]{3})",
                    lambda m: chr(
                        int(m.group(1), 8)
                    ),
                    source
                )

                return fs, source

    return None


def is_mounted(device):
    expected = (
        "cifs",
        f"//{device['host']}/{device['share']}"
    )

    return mount_info(device) == expected


def online(host):
    try:
        with socket.create_connection(
            (host, 445), timeout=2
        ):
            return True
    except OSError:
        return False


class Manager(Gtk.Window):

    def __init__(self):
        super().__init__(
            title="Synology Manager"
        )

        self.set_default_size(1000, 420)

        self.window_file = (
            CONFIG_DIR / "window.json"
        )

        try:
            geometry = json.loads(
                self.window_file.read_text()
            )

            self.resize(
                max(500, geometry["width"]),
                max(300, geometry["height"])
            )

        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.set_border_width(12)

        CONFIG_DIR.mkdir(
            parents=True, exist_ok=True
        )

        if CONFIG_FILE.exists():
            self.devices = config_store.load(
                CONFIG_FILE
            )
        else:
            self.devices = DEFAULT_DEVICES
            self.save()

        self.status = {}
        self.usage = {}
        self.usage_busy = set()
        self.usage_time = {}
        self.action_buttons = {}
        self.bookmark_error = None
        self.busy = set()
        self.busy_since = {}
        self.slow_logged = set()
        self.probing = set()
        self.suspended = set()
        self.power_state = power.load_state()
        self.power_error = None
        self.power_checks = {}
        self.power_busy = set()
        self.retry_after = {}
        self.failures = {}
        self.auto_blocked = set()

        for device in self.devices:
            device.setdefault("auto_mount", True)

        self.save()

        root = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=10
        )

        self.add(root)

        toolbar = Gtk.Box(spacing=6)

        button = Gtk.Button(label=tr('＋ Добавить'))
        button.connect("clicked", self.add_device)
        toolbar.pack_start(
            button, False, False, 0
        )

        root.pack_start(
            toolbar, False, False, 0
        )


        self.store = Gtk.ListStore(
            str, str, str, str, str, int
        )

        self.tree = Gtk.TreeView(
            model=self.store
        )

        self.tree.set_headers_visible(True)
        self.tree.set_enable_search(False)

        columns = [
            tr('Накопитель'),
            tr('Состояние'),
            tr('Всего'),
            tr('Занято'),
            tr('Свободно')
        ]

        for i, title in enumerate(columns):
            renderer = Gtk.CellRendererText()

            if i >= 2:
                renderer.set_property(
                    "xalign", 1.0
                )

            column = Gtk.TreeViewColumn(
                title, renderer, text=i
            )

            column.set_resizable(True)

            if i == 1:
                column.set_expand(True)

            self.tree.append_column(column)

        progress = Gtk.CellRendererText()
        progress.set_property("xalign", 0.5)

        progress_column = Gtk.TreeViewColumn(
            tr('Заполнение'), progress
        )

        progress_column.set_min_width(160)
        progress_column.set_resizable(True)

        progress_column.set_cell_data_func(
            progress, self.render_progress
        )

        self.tree.append_column(
            progress_column
        )

        self.tree.get_selection().connect(
            "changed", self.update_buttons
        )

        self.tree.connect(
            "row-activated",
            lambda *_: self.open_device()
        )

        self.tree.connect(
            "button-press-event",
            self.context_menu
        )

        scroll = Gtk.ScrolledWindow()
        scroll.add(self.tree)

        root.pack_start(
            scroll, True, True, 0
        )

        actions = Gtk.Box(spacing=8)

        for text, callback in [
            (tr('Подключить'), self.mount_device),
            (tr('Отключить'), self.unmount_device)
        ]:
            button = Gtk.Button(label=text)
            button.connect("clicked", callback)

            self.action_buttons[text] = button

            actions.pack_start(
                button, False, False, 0
            )

        root.pack_start(
            actions, False, False, 0
        )

        self.log_expander = Gtk.Expander(
            label=tr('Журнал событий')
        )

        self.log_expander.set_expanded(False)

        root.pack_start(
            self.log_expander, False, False, 0
        )

        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_monospace(True)

        self.log_buffer = (
            self.log_view.get_buffer()
        )

        log_scroll = Gtk.ScrolledWindow()
        log_scroll.set_min_content_height(110)
        log_scroll.add(self.log_view)

        self.log_expander.add(log_scroll)

        self.footer = Gtk.Label()
        self.footer.set_xalign(0)

        root.pack_start(
            self.footer, False, False, 0
        )

        self.connect(
            "destroy", self.on_destroy
        )

        self.connect(
            "delete-event", self.hide_window
        )

        self.tray = None

        for line in event_log.recent():
            self.log_buffer.insert(
                self.log_buffer.get_end_iter(),
                line + "\n"
            )

        self.log(
            tr('Synology Manager {p0} запущен').format(p0=VERSION)
        )

        if isinstance(event_log.LOG_ERROR, str):
            self.log(tr("Постоянный журнал недоступен: ") + event_log.LOG_ERROR)

        self.refresh()

        GLib.timeout_add_seconds(
            6, self.refresh
        )

        GLib.timeout_add_seconds(
            15, self.refresh_usage
        )



    def hide_window(self, *_):
        if self.tray is not None:
            self.hide()
            return True

        return False

    def request_exit(self):
        if self.busy:
            self.show_all()
            self.present()
            dialog = Gtk.MessageDialog(
                transient_for=self, modal=True,
                message_type=Gtk.MessageType.QUESTION,
                buttons=Gtk.ButtonsType.NONE,
                text=tr("Есть незавершённые операции. Закрыть менеджер?"),
            )
            dialog.format_secondary_text(tr(
                "Операции монтирования могут продолжиться в фоне. "
                "Не выключайте NAS до проверки результата."
            ))
            dialog.add_buttons(tr("Нет"), Gtk.ResponseType.NO, tr("Да"), Gtk.ResponseType.YES)
            response = dialog.run()
            dialog.destroy()
            if response != Gtk.ResponseType.YES:
                return
        self.destroy()

    def copy_path(self, device):
        clipboard = Gtk.Clipboard.get(
            Gdk.SELECTION_CLIPBOARD
        )

        clipboard.set_text(
            mount_path(device), -1
        )

        clipboard.store()

    def open_dsm(self, device):
        # DSM is independent of CIFS mounts and SMB availability.
        uri = f"http://{device['host']}:5000/"
        try:
            Gio.AppInfo.launch_default_for_uri(uri, None)
        except GLib.Error as exc:
            self.message(tr('Не удалось открыть DSM в браузере: ') + str(exc), True)

    def context_menu(self, tree, event):
        if event.button != 3:
            return False

        hit = tree.get_path_at_pos(
            int(event.x), int(event.y)
        )

        if hit is None:
            return False

        tree.set_cursor(hit[0])

        device = self.selected()

        if not device:
            return False

        name = device["name"]
        mounted = is_mounted(device)
        occupied = mount_info(device) is not None
        available = self.status.get(name) is True
        busy = name in self.busy

        menu = Gtk.Menu()

        def item(label, callback, enabled=True):
            widget = Gtk.MenuItem(label=label)

            widget.connect(
                "activate",
                lambda *_: callback()
            )

            widget.set_sensitive(enabled)
            menu.append(widget)

        item(
            tr('Открыть'),
            self.open_device,
            mounted and available and not busy
        )

        item(
            tr('Открыть DSM'),
            lambda: self.open_dsm(device)
        )

        item(
            tr('Подключить'),
            self.mount_device,
            available and not occupied and not busy
        )

        item(
            tr('Отключить'),
            self.unmount_device,
            mounted and not busy
        )

        menu.append(Gtk.SeparatorMenuItem())

        item(
            tr('Копировать локальный путь'),
            lambda: self.copy_path(device)
        )

        menu.append(Gtk.SeparatorMenuItem())

        settings = Gtk.MenuItem(
            label=tr('Свойства')
        )

        submenu = Gtk.Menu()

        connection = Gtk.MenuItem(
            label=tr('Параметры подключения')
        )

        connection.set_sensitive(
            not occupied and not busy
        )

        connection.connect(
            "activate", self.edit_device
        )

        submenu.append(connection)

        automatic = Gtk.MenuItem(
            label=tr('Автоподключение и пароль')
        )

        automatic.set_sensitive(not busy)

        automatic.connect(
            "activate", self.auto_settings
        )

        submenu.append(automatic)

        settings.set_submenu(submenu)
        menu.append(settings)

        item(
            tr('Удалить из менеджера'),
            self.remove_device,
            not occupied and not busy
        )

        menu.show_all()
        menu.popup_at_pointer(event)

        return True


    def update_caja_bookmarks(self):
        names = []

        for device in self.devices:
            name = device["name"]

            if (
                name not in self.busy
                and self.status.get(name) is True
                and is_mounted(device)
            ):
                names.append(name)

        try:
            caja_integration.sync(names)
            self.bookmark_error = None

        except Exception as exc:
            error = str(exc)

            if error != self.bookmark_error:
                self.bookmark_error = error

                self.log(
                    tr('Caja: ошибка обновления закладок: ')
                    + error
                )


    def related_devices(self, device):
        host = power.host_key(device)

        return [
            item for item in self.devices
            if power.host_key(item) == host
        ]

    def commit_power_state(self, proposed, interactive=False):
        try:
            power.save_state(proposed)
        except (OSError, ValueError) as exc:
            error = tr('Не удалось сохранить блокировки NAS: ') + str(exc)
            if error != self.power_error:
                self.log(error)
                self.power_error = error
            if interactive:
                self.message(
                    error + tr('\nИзменение блокировки не выполнено.'), True
                )
            return False
        self.power_state = proposed
        self.power_error = None
        return True

    def check_power_state(self, device):
        host = power.host_key(device)

        if (
            host not in self.power_state
            or host in self.power_busy
        ):
            return

        # Используем один источник проверок
        # на каждый зарегистрированный сервер.
        related = self.related_devices(device)

        if not related or related[0] != device:
            return

        available = self.status.get(
            device["name"]
        )

        if available is False:
            count = self.power_checks.get(host, 0) + 1
            self.power_checks[host] = count

            if count >= 3:
                proposed = self.power_state.copy()
                if power.mark_offline(proposed, host) and self.commit_power_state(proposed):

                    self.log(
                        host + tr(': NAS недоступен. Ожидание повторного включения.')
                    )

        elif available is True:
            self.power_checks[host] = 0

            proposed = self.power_state.copy()
            if power.mark_online(proposed, host) and self.commit_power_state(proposed):

                for item in related:
                    name = item["name"]
                    self.suspended.discard(name)
                    self.retry_after.pop(name, None)
                    self.failures.pop(name, None)

                self.log(
                    host + tr(': связь восстановлена. Автоподключение разрешено.')
                )

    def resume_power(self, device):
        host = power.host_key(device)

        if host in self.power_busy:
            return

        proposed = self.power_state.copy()
        proposed.pop(host, None)
        if not self.commit_power_state(proposed, interactive=True):
            return
        self.power_checks.pop(host, None)

        for item in self.related_devices(device):
            name = item["name"]
            self.suspended.discard(name)
            self.retry_after.pop(name, None)
            self.failures.pop(name, None)

        self.log(
            host + tr(': автоподключение разрешено')
        )

        self.refresh()

    def prepare_shutdown(self, *_):
        device = self.selected()

        if not device:
            return

        host = power.host_key(device)
        related = self.related_devices(device)

        if host in self.power_busy:
            return

        if self.status.get(device["name"]) is not True:
            self.message(
                tr('Накопитель недоступен')
            )
            return

        if any(
            item["name"] in self.busy
            for item in related
        ):
            self.message(
                tr('Дождись завершения текущих операций')
            )
            return

        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE,
            text=tr('Безопасно отключить накопитель?')
        )

        dialog.add_buttons(tr('Нет'), Gtk.ResponseType.NO, tr('Да'), Gtk.ResponseType.YES)

        dialog.format_secondary_text(
            tr('Будут размонтированы ресурсы: ')
            + ", ".join(
                item["name"] for item in related
            )
            + tr('.\n\nУбедитесь, что накопитель не используется другими устройствами и приложениями.')
        )

        response = dialog.run()
        dialog.destroy()

        if response != Gtk.ResponseType.YES:
            return

        # Повторно проверяем состояние после диалога.

        if any(
            item["name"] in self.busy
            for item in related
        ):
            self.message(
                tr('Выполняется другая операция')
            )
            return

        proposed = self.power_state.copy()
        proposed[host] = "waiting"
        if not self.commit_power_state(proposed, interactive=True):
            return
        self.power_checks[host] = 0

        self.power_busy.add(host)

        for item in related:
            self.busy.add(item["name"])
            self.suspended.add(item["name"])

        self.refresh_table()

        snapshots = [
            item.copy() for item in related
        ]

        def worker():
            error = None

            try:
                for item in snapshots:
                    current = mount_info(item)

                    if current is None:
                        continue

                    if not is_mounted(item):
                        raise RuntimeError(
                            tr('Точка монтирования занята: ')
                            + item["name"]
                        )

                    data = dict(item)
                    data["action"] = "unmount"

                    result = subprocess.run(
                        ["/usr/bin/pkexec", HELPER],
                        input=json.dumps(data),
                        text=True,
                        capture_output=True
                    )

                    if result.returncode != 0:
                        raise RuntimeError(
                            item["name"] + ": "
                            + result.stderr.strip()
                        )

                for item in snapshots:
                    if mount_info(item):
                        raise RuntimeError(
                            item["name"]
                            + tr(': остался смонтирован')
                        )

            except Exception as exc:
                error = str(exc)

            GLib.idle_add(finished, error)

        def finished(error):
            self.power_busy.discard(host)

            for item in snapshots:
                name = item["name"]
                self.busy.discard(name)
                self.usage.pop(name, None)
                self.usage_time.pop(name, None)

            self.refresh_table()

            if error:
                self.log(
                    host + tr(': безопасное отключение не завершено')
                )

                self.message(
                    tr('Не удалось безопасно размонтировать NAS.\n\n')
                    + error,
                    True
                )

            else:
                self.log(
                    host + tr(': ресурсы размонтированы')
                )

                self.log(
                    host + tr(': готов к физическому выключению')
                )

            self.refresh()

            return False

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def on_destroy(self, *_):
        width, height = self.get_size()

        try:
            self.window_file.write_text(
                json.dumps({
                    "width": width,
                    "height": height
                })
            )
        except OSError:
            pass

        application = self.get_application()

        if application:
            application.quit()

    def update_buttons(self, *_):
        device = self.selected()

        mounted = False
        available = False
        busy = False
        occupied = False

        if device:
            name = device["name"]
            mounted = is_mounted(device)
            occupied = mount_info(device) is not None
            available = self.status.get(name) is True
            busy = name in self.busy

        states = {
            tr('Подключить'): (
                available and not occupied
                and not busy
            ),
            tr('Отключить'): (
                mounted and not busy
            ),
            tr('Открыть в Caja'): (
                mounted and available
                and not busy
            )
        }

        for text, button in self.action_buttons.items():
            button.set_sensitive(
                bool(states.get(text))
            )

    def render_progress(
        self, column, renderer, model,
        iterator, *_args
    ):
        percent = model[iterator][5]

        if percent < 0:
            renderer.set_property(
                "markup",
                '<span foreground="#888888">—</span>'
            )
            return

        if percent >= 95:
            color = "#e05252"
        elif percent >= 90:
            color = "#e89b40"
        elif percent >= 75:
            color = "#d5b84c"
        else:
            color = "#79b85a"

        filled = round(percent / 10)
        empty = 10 - filled

        bar = (
            f'<span foreground="{color}">'
            + "█" * filled
            + '</span>'
            + '<span foreground="#666666">'
            + "░" * empty
            + '</span>'
            + f'  {percent}%'
        )

        renderer.set_property(
            "markup", bar
        )

    def refresh_usage(self):
        for device in self.devices:
            self.schedule_usage(device)

        return True

    def schedule_usage(self, device):
        name = device["name"]

        if (
            name in self.usage_busy
            or name in self.busy
            or self.status.get(name) is not True
            or not is_mounted(device)
            or time.monotonic()
               - self.usage_time.get(name, 0) < 15
        ):
            return

        self.usage_busy.add(name)
        snapshot = device.copy()

        def worker():
            info = None

            try:
                info = disk_usage.get_usage(
                    mount_path(snapshot)
                )
            except Exception:
                pass

            GLib.idle_add(finished, info)

        def finished(info):
            self.usage_busy.discard(name)
            self.usage_time[name] = time.monotonic()

            if (
                info is not None
                and snapshot in self.devices
                and is_mounted(snapshot)
                and self.status.get(name) is True
            ):
                self.usage[name] = info

            else:
                self.usage.pop(name, None)

            self.refresh_table()
            return False

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def save(self):
        config_store.save(
            CONFIG_FILE,
            self.devices
        )

    def commit_devices(self, devices):
        """Publish changes in memory only after validation and persistence."""
        try:
            config_store.save(CONFIG_FILE, devices)
        except (OSError, ValueError) as exc:
            self.message(tr('Не удалось сохранить настройки: ') + str(exc), True)
            return False
        self.devices = devices
        return True

    def log(self, text):
        event_log.write(text)

        time = datetime.now().strftime("%H:%M:%S")

        self.log_buffer.insert(
            self.log_buffer.get_end_iter(),
            f"[{time}] {text}\n"
        )

        mark = self.log_buffer.get_insert()

        self.log_buffer.move_mark(
            mark,
            self.log_buffer.get_end_iter()
        )

        self.log_view.scroll_mark_onscreen(mark)

        lines = self.log_buffer.get_line_count()

        if lines > 1000:
            self.log_buffer.delete(
                self.log_buffer.get_start_iter(),
                self.log_buffer.get_iter_at_line(
                    lines - 800
                )
            )

    def message(self, text, error=False):
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=(
                Gtk.MessageType.ERROR
                if error
                else Gtk.MessageType.INFO
            ),
            buttons=Gtk.ButtonsType.NONE,
            text=text
        )
        dialog.add_button(tr('ОК'), Gtk.ResponseType.OK)

        dialog.run()
        dialog.destroy()

    def selected(self):
        model, iterator = (
            self.tree.get_selection().get_selected()
        )

        if iterator is None:
            return None

        name = model[iterator][0]

        return next(
            (
                d for d in self.devices
                if d["name"] == name
            ),
            None
        )

    def refresh_table(self):
        selected = self.selected()

        selected_name = (
            selected["name"]
            if selected
            else None
        )

        rows = []

        connected = 0

        for device in device_order.ordered(self.devices, self.status):
            name = device["name"]
            mounted = is_mounted(device)
            available = self.status.get(name)

            if mounted:
                connected += 1

            if name in self.busy:
                state = tr('🟠 Выполняется операция')

            elif mounted:
                state = (
                    tr('🟢 Подключён')
                    if available is not False
                    else tr('🔴 Потеря связи')
                )

            elif mount_info(device):
                state = tr('🔴 Точка занята')

            elif available is False:
                state = tr('⚫ Недоступен')

            elif power.host_key(device) in self.power_state:
                state = tr('🟡 Готов к выключению')

            elif name in self.suspended:
                state = tr('🟡 Авто приостановлено')

            elif name in self.auto_blocked:
                state = tr('🟡 Требуется настройка')

            elif available is True:
                state = tr('🟡 Готов к подключению')

            elif available is False:
                state = tr('⚫ Недоступен')

            else:
                state = tr('⚪ Проверка')

            info = (
                self.usage.get(name, {})
                if mounted and available is True
                else {}
            )

            rows.append([
                name,
                state,
                info.get("total", "—"),
                info.get("used", "—"),
                info.get("free", "—"),
                info.get("percent", -1)
            ])

        existing = [
            list(row) for row in self.store
        ]

        if rows != existing:

            if (
                [row[0] for row in rows]
                == [row[0] for row in existing]
            ):
                for index, values in enumerate(rows):
                    iterator = self.store.get_iter(
                        str(index)
                    )

                    for column, value in enumerate(values):
                        if existing[index][column] != value:
                            self.store.set_value(
                                iterator,
                                column,
                                value
                            )

            else:
                self.store.clear()

                for values in rows:
                    iterator = self.store.append(values)

                    if values[0] == selected_name:
                        self.tree.get_selection().select_iter(
                            iterator
                        )

        available_count = sum(
            self.status.get(d["name"]) is True
            for d in self.devices
        )

        self.footer.set_text(
            tr('Доступно: {p0} из {p1}   |   Смонтировано: {p2}   |   Версия {p3}').format(p0=available_count, p1=len(self.devices), p2=connected, p3=VERSION)
        )

        self.update_buttons()

        if getattr(self, "tray", None):
            self.tray.update()

        self.update_caja_bookmarks()

    def probe_finished(self, device, result):
        name = device["name"]

        self.probing.discard(name)

        if device not in self.devices:
            return False

        previous = self.status.get(name)

        self.status[name] = result

        self.check_power_state(device)

        if previous != result:
            text = (
                tr('SMB доступен')
                if result
                else tr('недоступен')
            )

            self.log(f"{name}: {text}")

        if not result:
            if previous is True:
                self.suspended.discard(name)
                self.retry_after.pop(name, None)
                self.failures.pop(name, None)

        elif device.get("auto_mount", True):
            self.try_auto_mount(device)

        if not result:
            self.usage.pop(name, None)
            self.usage_time.pop(name, None)
        else:
            self.schedule_usage(device)

        self.refresh_table()

        return False

    def probe(self, device):
        result = online(device["host"])

        GLib.idle_add(
            self.probe_finished,
            device,
            result
        )

    def refresh(self, *_):
        now = time.monotonic()
        for name in self.busy:
            self.busy_since.setdefault(name, now)
            if now - self.busy_since[name] > 30 and name not in self.slow_logged:
                self.slow_logged.add(name)
                self.log(tr("{p0}: операция длится более 30 секунд. Повторный запуск заблокирован до завершения.").format(p0=name))
        for name in set(self.busy_since) - self.busy:
            self.busy_since.pop(name, None)
            self.slow_logged.discard(name)
        for device in self.devices:
            name = device["name"]

            if name not in self.probing:
                self.probing.add(name)

                threading.Thread(
                    target=self.probe,
                    args=(device.copy(),),
                    daemon=True
                ).start()

        self.refresh_table()

        return True

    def device_dialog(self, device=None):
        dialog = Gtk.Dialog(
            title=tr('Настройки накопителя'),
            transient_for=self,
            modal=True
        )

        dialog.add_buttons(
            tr('Отмена'),
            Gtk.ResponseType.CANCEL,
            tr('Сохранить'),
            Gtk.ResponseType.OK
        )

        grid = Gtk.Grid(
            column_spacing=12,
            row_spacing=12,
            margin=16
        )

        dialog.get_content_area().add(grid)

        fields = [
            ("name", tr('Название')),
            ("host", tr('IP или сетевое имя')),
            ("share", tr('Общая папка SMB')),
            ("user", tr('Пользователь'))
        ]

        entries = {}

        for row, (key, label) in enumerate(fields):
            widget = Gtk.Label(label=label)
            widget.set_xalign(0)

            entry = Gtk.Entry()
            entry.set_width_chars(32)

            if device:
                entry.set_text(device[key])
            elif key == "user":
                entry.set_text(os.environ["USER"])

            entries[key] = entry

            grid.attach(widget, 0, row, 1, 1)
            grid.attach(entry, 1, row, 1, 1)

        dialog.show_all()

        result = None

        while dialog.run() == Gtk.ResponseType.OK:
            data = {
                key: entry.get_text().strip()
                for key, entry in entries.items()
            }

            if not all(data.values()):
                self.message(
                    tr('Заполни все поля'), True
                )
                continue

            if not re.fullmatch(
                r"[A-Za-z0-9_-]{1,64}",
                data["name"]
            ):
                self.message(
                    tr('Название: латинские буквы, цифры, дефис и подчёркивание'),
                    True
                )
                continue

            if not re.fullmatch(
                r"[A-Za-z0-9_.-]{1,253}",
                data["host"]
            ):
                self.message(
                    tr('Некорректный адрес NAS'), True
                )
                continue

            if (
                data["share"] in (".", "..")
                or any(
                    c in data["share"]
                    for c in "/\\,\n\r\0"
                )
            ):
                self.message(
                    tr('Некорректная общая папка'), True
                )
                continue

            if any(
                d["name"] == data["name"]
                and d is not device
                for d in self.devices
            ):
                self.message(
                    tr('Такое название уже существует'),
                    True
                )
                continue

            data["auto_mount"] = (
                device.get("auto_mount", True)
                if device else True
            )

            try:
                config_store.validate([
                    item for item in self.devices if item is not device
                ] + [data])
            except ValueError as exc:
                self.message(str(exc), True)
                continue

            result = data
            break

        dialog.destroy()

        return result

    def add_device(self, *_):
        dialog = AddDeviceDialog(self)

        response = dialog.run()
        device = dialog.result

        dialog.destroy()

        if (
            response == Gtk.ResponseType.OK
            and device is not None
        ):
            if not self.commit_devices(self.devices + [device]):
                return

            self.log(
                device["name"] + tr(': добавлен')
            )

            self.refresh()

    def edit_device(self, *_):
        device = self.selected()

        if not device:
            return

        name = device["name"]

        if mount_info(device) or name in self.busy:
            self.message(
                tr('Сначала отключи накопитель')
            )
            return

        # Gtk.Dialog.run starts a nested event loop: monitoring keeps running.
        self.busy.add(name)
        try:
            updated = self.device_dialog(device)
        finally:
            self.busy.discard(name)

        if updated:
            if mount_info(device):
                self.message(tr('Сначала отключи накопитель'))
                return
            proposed = [updated if item is device else item for item in self.devices]
            if not self.commit_devices(proposed):
                self.refresh_table()
                return

            self.status.pop(name, None)
            self.suspended.discard(name)
            self.auto_blocked.discard(name)
            self.retry_after.pop(name, None)
            self.failures.pop(name, None)

            self.refresh()

    def remove_device(self, *_):
        device = self.selected()

        if not device:
            return

        name = device["name"]

        if mount_info(device) or name in self.busy:
            self.message(
                tr('Сначала отключи накопитель')
            )
            return

        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE,
            text=tr('Удалить {p0} из менеджера?').format(p0=name)
        )

        dialog.add_buttons(tr('Нет'), Gtk.ResponseType.NO, tr('Да'), Gtk.ResponseType.YES)

        dialog.format_secondary_text(
            tr('Данные на Synology не будут удалены.')
        )

        self.busy.add(name)
        try:
            response = dialog.run()
        finally:
            dialog.destroy()
            self.busy.discard(name)

        if response == Gtk.ResponseType.YES:
            if mount_info(device):
                self.message(tr('Сначала отключи накопитель'))
                return
            if not self.commit_devices([item for item in self.devices if item is not device]):
                self.refresh_table()
                return
            self.status.pop(name, None)

            self.log(tr('{p0}: удалён').format(p0=name))
            self.refresh()

    def password_dialog(self, device):
        dialog = Gtk.Dialog(
            title=tr('Пароль — {p0}').format(p0=device['name']),
            transient_for=self,
            modal=True
        )

        dialog.add_buttons(
            tr('Отмена'),
            Gtk.ResponseType.CANCEL,
            tr('Подключить'),
            Gtk.ResponseType.OK
        )

        dialog.set_default_response(
            Gtk.ResponseType.OK
        )

        box = dialog.get_content_area()
        box.set_spacing(10)
        box.set_border_width(15)

        box.add(Gtk.Label(
            label=tr('Пользователь: {p0}').format(p0=device['user'])
        ))

        entry = Gtk.Entry()
        entry.set_visibility(False)
        entry.set_activates_default(True)

        box.add(entry)

        remember = Gtk.CheckButton(
            label=tr('Сохранить пароль в Keyring')
        )
        remember.set_active(True)
        box.add(remember)

        dialog.show_all()
        entry.grab_focus()

        response = dialog.run()

        password = (
            entry.get_text()
            if response == Gtk.ResponseType.OK
            else None
        )

        save_password = remember.get_active()

        dialog.destroy()

        return password, save_password


    def auto_settings(self, *_):
        device = self.selected()

        if not device:
            self.message(tr('Выбери накопитель'))
            return

        name = device["name"]

        if name in self.busy:
            return

        dialog = Gtk.Dialog(
            title=tr('Автоподключение — ') + name,
            transient_for=self,
            modal=True
        )

        dialog.add_buttons(
            tr('Отмена'), Gtk.ResponseType.CANCEL,
            tr('Сохранить'), Gtk.ResponseType.OK
        )

        box = dialog.get_content_area()
        box.set_spacing(12)
        box.set_border_width(15)

        enabled = Gtk.CheckButton(
            label=tr('Подключать автоматически')
        )

        enabled.set_active(
            device.get("auto_mount", True)
        )

        box.add(enabled)

        box.add(Gtk.Label(
            label=tr('Пароль Synology')
        ))

        password = Gtk.Entry()
        password.set_visibility(False)
        password.set_placeholder_text(
            tr('Оставь пустым, чтобы не менять пароль')
        )
        box.add(password)

        forget = Gtk.CheckButton(
            label=tr('Удалить сохранённый пароль')
        )
        box.add(forget)

        dialog.show_all()

        self.busy.add(name)
        try:
            response = dialog.run()
        finally:
            self.busy.discard(name)

        if response != Gtk.ResponseType.OK:
            dialog.destroy()
            return

        new_password = password.get_text()
        should_forget = forget.get_active()

        updated = dict(device, auto_mount=enabled.get_active())

        dialog.destroy()

        if not self.commit_devices([
            updated if item is device else item for item in self.devices
        ]):
            return
        device = updated

        self.suspended.discard(name)
        self.auto_blocked.discard(name)
        self.retry_after.pop(name, None)
        self.failures.pop(name, None)

        self.busy.add(name)
        self.refresh_table()

        def worker():
            error = None

            try:
                if should_forget:
                    credentials.clear(device)
                elif new_password:
                    if not credentials.store(
                        device, new_password
                    ):
                        raise RuntimeError(
                            tr('Не удалось сохранить пароль')
                        )

            except Exception as exc:
                error = str(exc)

            GLib.idle_add(finished, error)

        def finished(error):
            self.busy.discard(name)

            if error:
                self.auto_blocked.add(name)
                self.message(error, True)
            else:
                if should_forget:
                    self.auto_blocked.add(name)

                self.log(
                    name + tr(': настройки сохранены')
                )

            self.refresh()
            return False

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def try_auto_mount(self, device):
        name = device["name"]

        if (
            not device.get("auto_mount", True)
            or power.host_key(device) in self.power_state
            or power.host_key(device) in self.power_busy
            or name in self.busy
            or name in self.suspended
            or name in self.auto_blocked
            or mount_info(device)
            or self.status.get(name) is not True
            or time.monotonic()
               < self.retry_after.get(name, 0)
        ):
            return

        self.operation(
            device, "mount", automatic=True
        )

    def operation(
        self,
        device,
        action,
        password=None,
        automatic=False,
        remember=False
    ):
        name = device["name"]

        if name in self.busy:
            return

        self.busy.add(name)

        data = dict(device)
        data["action"] = action

        self.refresh_table()

        def worker():
            secret = password
            missing = False
            warning = ""

            try:
                if action == "mount":
                    if secret is None:
                        secret = credentials.lookup(device)

                    if secret is None:
                        missing = True
                        raise RuntimeError(
                            tr('Пароль не сохранён')
                        )

                    data["password"] = secret

                result = subprocess.run(
                    ["/usr/bin/pkexec", HELPER],
                    input=json.dumps(data),
                    text=True,
                    capture_output=True
                )

                success = result.returncode == 0
                error = result.stderr.strip()

                if (
                    success
                    and action == "mount"
                    and remember
                ):
                    try:
                        if not credentials.store(
                            device, secret
                        ):
                            raise RuntimeError(
                                tr('Keyring не сохранил пароль')
                            )

                    except Exception as exc:
                        warning = str(exc)

            except Exception as exc:
                success = False
                error = str(exc)

            GLib.idle_add(
                self.operation_finished,
                device,
                action,
                success,
                error,
                automatic,
                missing,
                warning
            )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def operation_finished(
        self,
        device,
        action,
        success,
        error,
        automatic=False,
        missing=False,
        warning=""
    ):
        name = device["name"]
        self.busy.discard(name)

        if success:
            if action == "mount" and not automatic:
                host = power.host_key(device)

                if host in self.power_state:
                    proposed = self.power_state.copy()
                    proposed.pop(host, None)
                    if self.commit_power_state(proposed, interactive=True):
                        self.power_checks.pop(host, None)
                        for item in self.related_devices(device):
                            related_name = item["name"]
                            self.suspended.discard(related_name)
                            self.retry_after.pop(related_name, None)

            self.failures.pop(name, None)
            self.retry_after.pop(name, None)
            self.auto_blocked.discard(name)

            text = (
                tr('подключён')
                if action == "mount"
                else tr('отключён')
            )

            if automatic:
                text += tr(' автоматически')

            self.log(f"{name}: {text}")

            if warning:
                self.log(
                    name + tr(': пароль не сохранён')
                )
                self.message(warning, True)

        elif automatic:
            if missing:
                self.auto_blocked.add(name)
                self.log(
                    name + tr(': сохрани пароль через настройки автоподключения')
                )
            else:
                count = self.failures.get(name, 0) + 1
                self.failures[name] = count

                delay = min(
                    600, 15 * 2 ** min(count - 1, 6)
                )

                self.retry_after[name] = (
                    time.monotonic() + delay
                )

                self.log(
                    tr('{p0}: ошибка автоподключения. Повтор через {p1} сек.').format(p0=name, p1=delay)
                )

        else:
            self.log(tr('{p0}: ошибка операции').format(p0=name))

            self.message(
                error or tr('Операция отменена'),
                True
            )

        self.refresh()

        return False

    def mount_device(self, *_):
        device = self.selected()

        if not device or is_mounted(device):
            return

        name = device["name"]

        if name in self.busy:
            return

        if self.status.get(name) is not True:
            self.message(
                tr('Накопитель пока недоступен')
            )
            return

        host = power.host_key(device)

        if host in self.power_busy:
            return

        self.busy.add(name)
        self.refresh_table()

        def worker():
            password = None
            error = None

            try:
                password = credentials.lookup(device)
            except Exception as exc:
                error = str(exc)

            GLib.idle_add(
                finished, password, error
            )

        def finished(password, error):
            if error:
                self.log(
                    name + tr(': Keyring недоступен')
                )

            remember = False

            if password is None:
                password, remember = (
                    self.password_dialog(device)
                )

            self.busy.discard(name)

            if password is not None:
                self.suspended.discard(name)
                self.auto_blocked.discard(name)
                self.retry_after.pop(name, None)

                self.operation(
                    device,
                    "mount",
                    password,
                    remember=remember
                )
            else:
                self.refresh_table()

            return False

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def unmount_device(self, *_):
        device = self.selected()

        if device and is_mounted(device):
            self.prepare_shutdown()

    def open_device(self, *_):
        device = self.selected()

        if not device:
            return

        if not is_mounted(device):
            self.message(
                tr('Сначала подключи накопитель')
            )
            return

        if self.status.get(device["name"]) is False:
            self.message(
                tr('Связь с накопителем потеряна')
            )
            return

        subprocess.Popen(
            ["caja", mount_path(device)]
        )



class SynologyApplication(Gtk.Application):

    def __init__(self):
        super().__init__(
            application_id="local.synology.Manager",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE
        )

        self.window = None

    def present_window(self):
        if self.window is not None:
            self.window.present()
        return False

    def do_command_line(self, command_line):
        arguments = command_line.get_arguments()

        background = "--background" in arguments

        if self.window is None:
            try:
                self.window = Manager()

            except (OSError, ValueError, TypeError) as exc:
                dialog = Gtk.MessageDialog(
                    message_type=Gtk.MessageType.ERROR,
                    buttons=Gtk.ButtonsType.NONE,
                    text=tr('Не удалось загрузить настройки')
                )

                dialog.add_button(tr('ОК'), Gtk.ResponseType.OK)
                dialog.format_secondary_text(
                    str(exc)
                    + tr('\nНастройки не были сброшены.')
                )

                dialog.run()
                dialog.destroy()
                return 1

            self.add_window(self.window)

            try:
                self.window.tray = TrayManager(
                    self.window
                )
            except Exception as exc:
                self.window.log(
                    tr('Ошибка системного трея: ')
                    + str(exc)
                )

            if (
                not background
                or self.window.tray is None
            ):
                self.window.show_all()
                GLib.idle_add(self.present_window)

        elif not background:
            self.window.show_all()
            self.window.present()

        return 0


if __name__ == "__main__":
    application = SynologyApplication()

    raise SystemExit(
        application.run(sys.argv)
    )
