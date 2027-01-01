from i18n import tr
import re
import getpass
import threading

from gi.repository import Gtk, GLib

import credentials
import discovery


class AddDeviceDialog(Gtk.Dialog):

    def __init__(self, parent):
        super().__init__(
            title=tr('Добавление сетевого накопителя'),
            transient_for=parent,
            modal=True
        )

        self.parent = parent
        self.result = None
        self.closed = False
        self.working = False

        self.set_default_size(680, 560)

        self.add_buttons(
            tr('Отмена'), Gtk.ResponseType.CANCEL,
            tr('Добавить'), Gtk.ResponseType.OK
        )

        self.add_button_widget = (
            self.get_widget_for_response(
                Gtk.ResponseType.OK
            )
        )

        box = self.get_content_area()
        box.set_spacing(10)
        box.set_border_width(14)

        self.search_button = Gtk.Button(
            label=tr('Найти накопители в сети')
        )

        self.search_button.connect(
            "clicked", self.search
        )

        box.pack_start(
            self.search_button, False, False, 0
        )

        self.servers = Gtk.ListStore(str, str)

        self.server_tree = Gtk.TreeView(
            model=self.servers
        )

        for index, title in enumerate(
            (tr('Сетевое имя'), tr('IP-адрес'))
        ):
            column = Gtk.TreeViewColumn(
                title,
                Gtk.CellRendererText(),
                text=index
            )

            column.set_expand(index == 0)
            self.server_tree.append_column(column)

        self.server_tree.connect(
            "row-activated", self.choose_server
        )

        self.server_tree.get_selection().connect(
            "changed", self.select_server
        )

        scroll = Gtk.ScrolledWindow()
        scroll.set_min_content_height(125)
        scroll.add(self.server_tree)

        box.pack_start(scroll, True, True, 0)

        grid = Gtk.Grid(
            column_spacing=12,
            row_spacing=9
        )

        box.pack_start(grid, False, False, 0)

        self.name = Gtk.Entry()
        self.host = Gtk.Entry()
        self.user = Gtk.Entry()
        self.password = Gtk.Entry()

        self.user.set_text(getpass.getuser())
        self.password.set_visibility(False)

        fields = [
            (tr('Название'), self.name),
            (tr('Адрес NAS'), self.host),
            (tr('Пользователь'), self.user),
            (tr('Пароль'), self.password)
        ]

        for row, (label, entry) in enumerate(fields):
            widget = Gtk.Label(label=label)
            widget.set_xalign(0)

            entry.set_hexpand(True)

            grid.attach(widget, 0, row, 1, 1)
            grid.attach(entry, 1, row, 1, 1)

        self.shares_button = Gtk.Button(
            label=tr('Получить список общих папок')
        )

        self.shares_button.connect(
            "clicked", self.fetch_shares
        )

        grid.attach(
            self.shares_button, 1, 4, 1, 1
        )

        self.share = Gtk.ComboBoxText.new_with_entry()

        label = Gtk.Label(label=tr('Общая папка'))
        label.set_xalign(0)

        grid.attach(label, 0, 5, 1, 1)
        grid.attach(self.share, 1, 5, 1, 1)

        self.path_label = Gtk.Label()
        self.path_label.set_xalign(0)

        label = Gtk.Label(label=tr('Локальный путь'))
        label.set_xalign(0)

        grid.attach(label, 0, 6, 1, 1)
        grid.attach(self.path_label, 1, 6, 1, 1)

        self.name.connect(
            "changed", self.update_path
        )

        self.remember = Gtk.CheckButton(
            label=tr('Сохранить пароль в Keyring')
        )

        self.remember.set_active(True)

        self.auto = Gtk.CheckButton(
            label=tr('Подключать автоматически')
        )

        self.auto.set_active(True)

        self.auto.connect(
            "toggled", self.auto_changed
        )

        self.remember.connect(
            "toggled", self.remember_changed
        )

        box.pack_start(
            self.remember, False, False, 0
        )

        box.pack_start(
            self.auto, False, False, 0
        )

        self.test_button = Gtk.Button(
            label=tr('Проверить подключение')
        )

        self.test_button.connect(
            "clicked", self.test
        )

        box.pack_start(
            self.test_button, False, False, 0
        )

        self.status = Gtk.Label(
            label=tr('Выбери NAS или введи его адрес')
        )

        self.status.set_xalign(0)
        self.status.set_line_wrap(True)

        box.pack_start(
            self.status, False, False, 0
        )

        self.inputs = [
            self.name,
            self.host,
            self.user,
            self.password,
            self.share,
            self.server_tree,
            self.remember,
            self.auto,
            self.search_button,
            self.shares_button,
            self.test_button,
            self.add_button_widget
        ]

        self.connect(
            "response", self.on_response
        )

        self.connect(
            "destroy", self.on_destroy
        )

        self.update_path()

        self.show_all()

    def on_destroy(self, *_):
        self.closed = True

    def auto_changed(self, *_):
        if self.auto.get_active():
            self.remember.set_active(True)

    def remember_changed(self, *_):
        if not self.remember.get_active():
            self.auto.set_active(False)

    def update_path(self, *_):
        name = self.name.get_text().strip()

        self.path_label.set_text(
            "/mnt/nas/" + name
        )

    def set_busy(self, busy):
        self.working = busy

        for widget in self.inputs:
            widget.set_sensitive(not busy)

    def background(self, work, finished):
        if self.working:
            return

        self.set_busy(True)

        def worker():
            result = None
            error = None

            try:
                result = work()
            except Exception as exc:
                error = str(exc)

            GLib.idle_add(
                complete, result, error
            )

        def complete(result, error):
            if self.closed:
                return False

            self.set_busy(False)

            if error:
                self.status.set_text(error)
            else:
                finished(result)

            return False

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def search(self, *_):
        self.status.set_text(
            tr('Поиск SMB-серверов в локальной сети...')
        )

        def finished(devices):
            self.servers.clear()

            for device in devices:
                self.servers.append([
                    device["host"],
                    device["address"]
                ])

            if devices:
                self.status.set_text(
                    tr('Обнаружено устройств: {p0}').format(p0=len(devices))
                )
            else:
                self.status.set_text(
                    tr('Устройства не обнаружены. Можно указать адрес вручную.')
                )

        self.background(
            discovery.discover,
            finished
        )

    def select_server(self, selection):
        model, iterator = selection.get_selected()

        if iterator is None:
            return

        host = model[iterator][0]

        self.host.set_text(host)

        name = host.split(".")[0]

        if "_" in name:
            name = name.split("_", 1)[1]

        name = re.sub(
            r"[^A-Za-z0-9_-]", "_", name
        )[:64]

        self.name.set_text(name.upper())

        self.share.remove_all()
        self.share.get_child().set_text("")

    def choose_server(self, *_):
        self.select_server(
            self.server_tree.get_selection()
        )

    def auth(self):
        host = self.host.get_text().strip()
        user = self.user.get_text().strip()
        password = self.password.get_text()

        if not discovery.valid_host(host):
            raise ValueError(
                tr('Укажи корректный адрес NAS')
            )

        if not user:
            raise ValueError(
                tr('Укажи имя пользователя')
            )

        if not password:
            raise ValueError(
                tr('Введи пароль Synology')
            )

        return host, user, password

    def fetch_shares(self, *_):
        try:
            host, user, password = self.auth()
        except ValueError as exc:
            self.status.set_text(str(exc))
            return

        self.status.set_text(
            tr('Получение списка общих папок...')
        )

        def finished(shares):
            self.share.remove_all()
            self.share.get_child().set_text("")

            for share in shares:
                self.share.append_text(share)

            if "home" in shares:
                self.share.set_active(
                    shares.index("home")
                )
            elif shares:
                self.share.set_active(0)

            self.status.set_text(
                tr('Найдено общих папок: {p0}. Выбери нужную папку.').format(p0=len(shares))
            )

        self.background(
            lambda: discovery.list_shares(
                host, user, password
            ),
            finished
        )

    def collect(self):
        host, user, password = self.auth()

        name = self.name.get_text().strip()
        share = self.share.get_child().get_text().strip()

        if not re.fullmatch(
            r"[A-Za-z0-9_-]{1,64}", name
        ):
            raise ValueError(
                tr('Название: латинские буквы, цифры, дефис и подчёркивание')
            )

        if not discovery.valid_share(share):
            raise ValueError(
                tr('Выбери или укажи общую папку')
            )

        for device in self.parent.devices:
            if device["name"].casefold() == name.casefold():
                raise ValueError(
                    tr('Такое название уже используется')
                )

            if (
                device["host"].lower().rstrip(".")
                    == host.lower().rstrip(".")
                and device["share"].casefold()
                    == share.casefold()
            ):
                raise ValueError(
                    tr('Эта общая папка уже добавлена')
                )

        device = {
            "name": name,
            "host": host,
            "share": share,
            "user": user,
            "auto_mount": self.auto.get_active()
        }

        return device, password

    def test(self, *_):
        try:
            device, password = self.collect()
        except ValueError as exc:
            self.status.set_text(str(exc))
            return

        self.status.set_text(
            tr('Проверка подключения к общей папке...')
        )

        self.background(
            lambda: discovery.check_share(
                device["host"],
                device["user"],
                password,
                device["share"]
            ),
            lambda result: self.status.set_text(
                tr('Подключение успешно. Общая папка доступна.')
            )
        )

    def on_response(self, dialog, response):
        if response != Gtk.ResponseType.OK:
            return

        if self.result is not None:
            return

        dialog.stop_emission_by_name("response")

        if self.working:
            return

        try:
            device, password = self.collect()
        except ValueError as exc:
            self.status.set_text(str(exc))
            return

        remember = self.remember.get_active()

        self.status.set_text(
            tr('Проверка и сохранение настроек...')
        )

        def work():
            discovery.check_share(
                device["host"],
                device["user"],
                password,
                device["share"]
            )

            if remember:
                if not credentials.store(
                    device, password
                ):
                    raise RuntimeError(
                        tr('Keyring не сохранил пароль')
                    )

            return device

        def finished(result):
            self.result = result
            self.response(Gtk.ResponseType.OK)

        self.background(work, finished)
