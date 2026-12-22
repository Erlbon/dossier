"""Cloud services through rclone in the window (cards 130-135, 2026-12-22): finding or downloading rclone, making a connection from
rclone's own list of services, opening it, and taking it away again. The file system itself is ``core/rcloneclient.py``."""
from __future__ import annotations

import os

from PyQt6.QtWidgets import QCheckBox, QComboBox, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout

from ..core import rcloneclient, servers
from ..core.sftpfs import Session
from .background import run_in_background
from .owned_dialog import OwnedDialog

OAUTH_INTERNALS = ("client_id", "client_secret", "token", "auth_url", "token_url")      # rclone brings its own app; the sign-in fills these


def _applies(option: dict, provider: str) -> bool:
    """Whether a setting belongs to the chosen flavour (an S3 setting that is only for some of the S3 services)."""
    only = option.get("Provider") or ""
    if not only:
        return True
    negate = only.startswith("!")
    return (provider in only.lstrip("!").split(",")) != negate


class CloudServiceDialog(OwnedDialog):
    """Which service, and its settings, made from what rclone says about each: the common ones, and every one on request."""

    def __init__(self, parent, services: list) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add a Cloud Service")
        self.setMinimumWidth(520)
        self._services = services
        layout = QVBoxLayout(self)
        top = QFormLayout()
        self.service_box = QComboBox()
        for s in services:
            self.service_box.addItem(s["Description"].split(",")[0][:70], s["Name"])
        top.addRow("Service", self.service_box)
        layout.addLayout(top)
        self.advanced = QCheckBox("Show every setting")
        layout.addWidget(self.advanced)
        self.form = QFormLayout()
        layout.addLayout(self.form)
        self.note = QLabel("Services that sign in through the browser open it when you press Add; Dossier never sees your password. "
                           "Leave a setting empty to use rclone's own default.")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.addButton("Add", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._fields: dict = {}
        self.service_box.currentIndexChanged.connect(self._rebuild)
        self.advanced.toggled.connect(self._rebuild)
        self._rebuild()

    def service(self) -> str:
        return self.service_box.currentData()

    def _options(self) -> list:
        chosen = next(s for s in self._services if s["Name"] == self.service())
        return [o for o in chosen["Options"] if not o.get("Hide") and o["Name"] not in OAUTH_INTERNALS
                and (self.advanced.isChecked() or not o.get("Advanced"))]

    def _rebuild(self, *_args) -> None:
        kept = {name: self._text(widget) for name, widget in self._fields.items()}
        while self.form.rowCount():
            self.form.removeRow(0)
        self._fields = {}
        for option in self._options():
            name = option["Name"]
            if option.get("Type") == "bool":
                widget = QCheckBox()
                widget.setChecked(str(option.get("DefaultStr", "")).lower() == "true")
            else:
                examples = option.get("Examples") or []
                widget = QComboBox() if examples else QLineEdit()
                if examples:
                    widget.setEditable(True)
                    widget.addItem("")
                    for e in examples:
                        widget.addItem(str(e["Value"]), e["Value"])
                    widget.setCurrentIndex(0)
                else:
                    widget.setPlaceholderText(str(option.get("DefaultStr", "")))
                    if option.get("IsPassword") or option.get("Sensitive"):
                        widget.setEchoMode(QLineEdit.EchoMode.Password)
            widget.setToolTip(option.get("Help", ""))
            widget.setProperty("option", option)
            if name in kept:
                self._set(widget, kept[name])
            self._fields[name] = widget
            self.form.addRow(name.replace("_", " ").capitalize() + (" *" if option.get("Required") else ""), widget)
            if name == "provider":
                (widget.currentTextChanged if isinstance(widget, QComboBox) else widget.textChanged).connect(self._show_matching)
        self._show_matching()

    def _show_matching(self, *_args) -> None:
        provider = self._text(self._fields["provider"]) if "provider" in self._fields else ""
        for row, (name, widget) in enumerate(self._fields.items()):
            self.form.setRowVisible(row, _applies(widget.property("option"), provider))

    @staticmethod
    def _text(widget) -> str:
        if isinstance(widget, QCheckBox):
            return "true" if widget.isChecked() else "false"
        return widget.currentText().strip() if isinstance(widget, QComboBox) else widget.text().strip()

    @staticmethod
    def _set(widget, text: str) -> None:
        if isinstance(widget, QCheckBox):
            widget.setChecked(text == "true")
        elif isinstance(widget, QComboBox):
            widget.setCurrentText(text)
        else:
            widget.setText(text)

    def values(self) -> dict:
        """The settings the owner gave: what is empty, hidden for this flavour, or a tick left as rclone's default is not sent."""
        provider = self._text(self._fields["provider"]) if "provider" in self._fields else ""
        out = {}
        for name, widget in self._fields.items():
            option = widget.property("option")
            text = self._text(widget)
            if not _applies(option, provider):
                continue
            if isinstance(widget, QCheckBox):
                if text != str(option.get("DefaultStr", "")).lower():
                    out[name] = text
            elif text:
                out[name] = text
        return out


class CloudServicesMixin:
    def rclone_folder(self) -> str:
        return os.path.dirname(self.settings.fileName())

    def rclone_exe(self) -> str:
        return rcloneclient.find_rclone(rcloneclient.tools_dir(self.rclone_folder()))

    def rclone_conf(self) -> str:
        return rcloneclient.config_path(self.rclone_folder())

    def add_cloud_service(self, conn: servers.Connection) -> None:
        """The dialog for a new cloud connection was accepted: make sure rclone is there, then ask which service, then make it."""
        exe = self.rclone_exe()
        if exe:
            self._cloud_program_ready(conn, exe)
        elif not rcloneclient.can_download():
            self.dialogs.info("Add a Cloud Service", "Dossier needs the program rclone for cloud services, and it was not found. "
                              + rcloneclient.INSTALL_HINT)
        elif self.dialogs.confirm("Add a Cloud Service", f"Cloud services work through the free program rclone (rclone.org), which is not on "
                                  f"this computer. Download rclone {rcloneclient.RCLONE_VERSION} (31 MB) from rclone.org? Dossier checks its "
                                  "checksum and keeps it in its own settings folder.", "Download"):
            tools = rcloneclient.tools_dir(self.rclone_folder())
            run_in_background(self, self.cmd_runner, "Downloading rclone",
                              lambda progress, cancel: rcloneclient.download_rclone(tools, progress, cancel),
                              on_result=lambda found: self._cloud_program_ready(conn, found), tracked=self._size_jobs,
                              failed_title="Download rclone")

    def _cloud_program_ready(self, conn: servers.Connection, exe: str) -> None:
        try:
            key = rcloneclient.config_key(servers.get_secret, servers.set_secret, self.rclone_conf())
        except OSError as e:
            self.dialogs.info("Add a Cloud Service", str(e))
            return
        if not key:
            self.dialogs.info("Add a Cloud Service", "This computer has no password store, and Dossier keeps the key to its cloud settings "
                              "there, so a cloud service cannot be added here.")
            return
        conf = self.rclone_conf()
        run_in_background(self, self.cmd_runner, "Looking up the cloud services", lambda progress, cancel: rcloneclient.providers(exe, conf, key),
                          on_result=lambda found: self._cloud_service_asked(conn, exe, key, found), tracked=self._size_jobs,
                          indeterminate=True, failed_title="Add a Cloud Service")

    def _cloud_service_asked(self, conn: servers.Connection, exe: str, key: str, found: list) -> None:
        dlg = CloudServiceDialog(self, found)
        if not self._ask_server(dlg):
            return
        conn.service = dlg.service()
        conf, values = self.rclone_conf(), dlg.values()

        def make(progress, cancel):
            progress(0, 0)
            rcloneclient.create_remote(exe, conf, key, conn.host, conn.service, values, cancel)

        run_in_background(self, self.cmd_runner, f"Setting up {conn.name} (finish in your browser if it opens)", make,
                          on_result=lambda _result: self._cloud_service_made(conn), tracked=self._size_jobs, indeterminate=True,
                          failed_title="Add a Cloud Service")

    def _cloud_service_made(self, conn: servers.Connection) -> None:
        self._save_connections(self.connections() + [conn])
        self._say(f"Added {conn.name} to the Home page")

    def forget_cloud_service(self, conn: servers.Connection) -> None:
        """Take the connection's remote out of Dossier's rclone file (a missing program or remote is nothing to complain about)."""
        exe, conf = self.rclone_exe(), self.rclone_conf()
        key = servers.get_secret(rcloneclient.KEY_ACCOUNT)
        if not (exe and key and os.path.isfile(conf)):
            return
        run_in_background(self, self.cmd_runner, f"Removing {conn.name}", lambda progress, cancel: rcloneclient.delete_remote(exe, conf, key, conn.host),
                          on_result=lambda _result: None, tracked=self._size_jobs, indeterminate=True, failed_title="Remove the Server")

    def connect_cloud_service(self, conn: servers.Connection, then) -> None:
        exe = self.rclone_exe()
        key = servers.get_secret(rcloneclient.KEY_ACCOUNT)
        if not (exe and key):
            self.dialogs.info("Connect", "The program rclone was not found, or the key to your cloud connections could not be read from the "
                              "system's password store. Try again, or add a cloud service to see which it is.")
            return
        conf = self.rclone_conf()

        token = {}

        def open_it(progress, cancel):
            token["cancel"] = cancel
            progress(0, 0)
            client = rcloneclient.RcloneClient(exe, conf, key, conn.host)
            client.connect(cancel)
            return client

        def opened(client) -> None:
            if token["cancel"].cancelled:                        # also when it was connected at that very moment
                if client is not None:
                    client.close()
                self._say("Cancelled")
                return
            self._cloud_connected(conn, client, then)

        run_in_background(self, self.cmd_runner, f"Opening {conn.name}", open_it, on_result=opened, tracked=self._size_jobs,
                          indeterminate=True, partial_on_cancel=True, failed_title="Connect")

    def _cloud_connected(self, conn: servers.Connection, client, then) -> None:
        session = Session(conn.authority(), client, read_only=conn.read_only, scheme=conn.protocol, service=conn.service)
        self.server_fs(conn).add_session(session)
        self._say(f"Connected to {conn.name}" + (" (read-only)" if conn.read_only else ""))
        for panel in (self.left, self.right):
            if panel.is_home:
                panel.refresh()
        then(session)
