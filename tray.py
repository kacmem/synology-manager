from i18n import tr
import gi
import i18n
from autostart import autostart_enabled, set_autostart

gi.require_version("AyatanaAppIndicator3", "0.1")

gi.require_version("Gtk", "3.0")

from gi.repository import Gtk
from gi.repository import AyatanaAppIndicator3 as Indicator


class TrayManager:

    def __init__(self, manager):
        self.manager = manager
        self.signature = None

        self.indicator = Indicator.Indicator.new(
            "synology-manager",
            "network-server",
            Indicator.IndicatorCategory.SYSTEM_SERVICES
        )

        self.indicator.set_status(
            Indicator.IndicatorStatus.ACTIVE
        )

        self.update()

    def show(self, *_):
        self.manager.show_all()
        self.manager.present()

    def open_device(self, device):
        import subprocess

        subprocess.Popen([
            "caja",
            "/mnt/nas/" + device["name"]
        ])

    def add_device(self, *_):
        self.show()
        self.manager.add_device()

    def toggle_autostart(self, item):
        try:
            set_autostart(item.get_active())
        except (OSError, ValueError) as exc:
            self.manager.message(str(exc), True)
            self.signature = None
            self.update()

    def select_language(self, item, code):
        if not item.get_active():
            return
        try:
            i18n.save_language(code)
        except (OSError, ValueError) as exc:
            self.manager.message(str(exc), True)
            return
        self.manager.message(tr('Язык сохранён. Перезапустите приложение через «Выход» в трее.'))

    def quit(self, *_):
        self.manager.request_exit()

    def update(self):
        manager = self.manager

        rows = tuple(
            (
                row[0],
                row[1],
                row[5]
            )
            for row in manager.store
        )

        signature = (
            rows,
            autostart_enabled()
        )

        if signature == self.signature:
            return

        self.signature = signature

        menu = Gtk.Menu()

        connected = False
        warning = False
        working = False

        for name, state, percent in rows:

            if state == tr('🔴 Потеря связи'):
                warning = True

            if state == tr('🟠 Выполняется операция'):
                working = True

            label = name + " — " + state

            if percent >= 0:
                label += f" ({percent}%)"

            item = Gtk.MenuItem(label=label)

            device = next(
                (
                    d for d in manager.devices
                    if d["name"] == name
                ),
                None
            )

            ready = (
                device is not None
                and state == tr('🟢 Подключён')
                and manager.status.get(name) is True
            )

            if ready:
                connected = True

                item.connect(
                    "activate",
                    lambda _, d=device:
                        self.open_device(d)
                )

            item.set_sensitive(ready)
            menu.append(item)

        menu.append(Gtk.SeparatorMenuItem())

        for text, callback in [
            (tr('Открыть менеджер'), self.show),
            (tr('Добавить накопитель'), self.add_device)
        ]:
            item = Gtk.MenuItem(label=text)
            item.connect("activate", callback)
            menu.append(item)

        menu.append(Gtk.SeparatorMenuItem())

        auto = Gtk.CheckMenuItem(
            label=tr('Автозапуск при входе в систему')
        )

        auto.set_active(autostart_enabled())

        auto.connect(
            "toggled", self.toggle_autostart
        )

        menu.append(auto)

        menu.append(Gtk.SeparatorMenuItem())

        language_menu = Gtk.MenuItem(label="🌐 Language")
        languages = Gtk.Menu()
        group = None
        for code, native_name in i18n.LANGUAGES.items():
            choice = Gtk.RadioMenuItem.new_with_label(group, native_name)
            group = choice.get_group()
            choice.set_active(code == i18n.preference())
            choice.connect("toggled", self.select_language, code)
            languages.append(choice)
        language_menu.set_submenu(languages)
        menu.append(language_menu)

        exit_item = Gtk.MenuItem(label=tr('Выход'))
        exit_item.connect("activate", self.quit)

        menu.append(exit_item)

        if warning:
            icon = "dialog-warning"
        elif working:
            icon = "network-transmit-receive"
        elif connected:
            icon = "network-server"
        else:
            icon = "network-offline"

        self.indicator.set_icon_full(
            icon, "Synology Manager"
        )

        menu.show_all()

        self.menu = menu
        self.indicator.set_menu(menu)
