#!/usr/bin/env python3
"""
TV Remote App - Controle remoto simples para Philips Android TV
Baseado no POP: Controlar a TV Philips Android pelo PC (Windows)
"""

import threading
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.storage.jsonstore import JsonStore
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from tv_protocol import AndroidTVController, is_pairing_required

# O transporte é implementado por androidtvremote2 (Android TV Remote Protocol v2).
STORE_FILE = "tv_remote_config.json"
DEFAULT_TV_IP = "192.168.1.128"


class TVRemoteApp(App):
    """App principal - tela única simples"""

    def build(self):
        self.title = "TV Remote"
        self.controller = None
        user_data_dir = Path(self.user_data_dir)
        user_data_dir.mkdir(parents=True, exist_ok=True)
        self.store = JsonStore(str(user_data_dir / STORE_FILE))

        # Layout principal
        main_layout = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(10))

        # Status bar
        status_layout = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(50))
        self.status_label = Label(text="Desconectado", color=(1, 0.3, 0.3, 1), size_hint_x=0.7)
        self.ip_label = Label(text="IP: não configurado", size_hint_x=0.3, halign="right")
        status_layout.add_widget(self.status_label)
        status_layout.add_widget(self.ip_label)
        main_layout.add_widget(status_layout)

        # Scroll para o controle
        scroll = ScrollView()
        content = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))

        # Botão Conectar/Desconectar
        self.btn_connect = Button(
            text="Conectar", size_hint_y=None, height=dp(50), background_color=(0.2, 0.6, 0.9, 1)
        )
        self.btn_connect.bind(on_press=self.toggle_connection)
        content.add_widget(self.btn_connect)

        # Navegação (D-pad)
        content.add_widget(Label(text="Navegação", size_hint_y=None, height=dp(30), bold=True))

        nav_grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(200))

        nav_grid.add_widget(Label())
        btn_up = Button(text="▲", font_size=dp(24))
        btn_up.bind(on_press=lambda x: self.send_key("UP"))
        nav_grid.add_widget(btn_up)
        nav_grid.add_widget(Label())

        btn_left = Button(text="◀", font_size=dp(24))
        btn_left.bind(on_press=lambda x: self.send_key("LEFT"))
        nav_grid.add_widget(btn_left)

        btn_ok = Button(text="OK", font_size=dp(20), bold=True, background_color=(0.2, 0.7, 0.3, 1))
        btn_ok.bind(on_press=lambda x: self.send_key("OK"))
        nav_grid.add_widget(btn_ok)

        btn_right = Button(text="▶", font_size=dp(24))
        btn_right.bind(on_press=lambda x: self.send_key("RIGHT"))
        nav_grid.add_widget(btn_right)

        nav_grid.add_widget(Label())
        btn_down = Button(text="▼", font_size=dp(24))
        btn_down.bind(on_press=lambda x: self.send_key("DOWN"))
        nav_grid.add_widget(btn_down)
        nav_grid.add_widget(Label())

        content.add_widget(nav_grid)

        # Botões de ação
        content.add_widget(Label(text="Ações", size_hint_y=None, height=dp(30), bold=True))

        action_grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(120))

        btn_back = Button(text="⬅ Voltar")
        btn_back.bind(on_press=lambda x: self.send_key("BACK"))
        action_grid.add_widget(btn_back)

        btn_home = Button(text="🏠 Home", background_color=(0.3, 0.5, 0.8, 1))
        btn_home.bind(on_press=lambda x: self.send_key("HOME"))
        action_grid.add_widget(btn_home)

        btn_menu = Button(text="☰ Menu")
        btn_menu.bind(on_press=lambda x: self.send_key("MENU"))
        action_grid.add_widget(btn_menu)

        content.add_widget(action_grid)

        # Volume e Canal
        content.add_widget(Label(text="Volume / Canal", size_hint_y=None, height=dp(30), bold=True))

        vol_grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(160))

        btn_vol_up = Button(text="🔊+\nVol +")
        btn_vol_up.bind(on_press=lambda x: self.send_key("VOLUME_UP"))
        vol_grid.add_widget(btn_vol_up)

        btn_ch_up = Button(text="CH+")
        btn_ch_up.bind(on_press=lambda x: self.send_key("CHANNEL_UP"))
        vol_grid.add_widget(btn_ch_up)

        btn_mute = Button(text="🔇\nMute", background_color=(0.8, 0.3, 0.3, 1))
        btn_mute.bind(on_press=lambda x: self.send_key("VOLUME_MUTE"))
        vol_grid.add_widget(btn_mute)

        btn_vol_down = Button(text="🔊-\nVol -")
        btn_vol_down.bind(on_press=lambda x: self.send_key("VOLUME_DOWN"))
        vol_grid.add_widget(btn_vol_down)

        btn_ch_down = Button(text="CH-")
        btn_ch_down.bind(on_press=lambda x: self.send_key("CHANNEL_DOWN"))
        vol_grid.add_widget(btn_ch_down)

        content.add_widget(vol_grid)

        # Power
        btn_power = Button(
            text="⏻ POWER",
            size_hint_y=None,
            height=dp(60),
            background_color=(0.9, 0.2, 0.2, 1),
            font_size=dp(24),
            bold=True,
        )
        btn_power.bind(on_press=lambda x: self.send_key("POWER"))
        content.add_widget(btn_power)

        scroll.add_widget(content)
        main_layout.add_widget(scroll)

        # Carrega IP salvo
        self.load_config()

        return main_layout

    def load_config(self):
        """Carrega IP salvo"""
        try:
            if self.store.exists("config"):
                config = self.store.get("config")
                self.ip_label.text = f"IP: {config.get('ip', 'não configurado')}"
        except Exception:
            Logger.exception("TVRemote: erro ao carregar config")

    def save_config(self, ip):
        """Salva IP"""
        try:
            self.store.put("config", ip=ip)
            self.ip_label.text = f"IP: {ip}"
        except Exception as e:
            Logger.error(f"TVRemote: Erro ao salvar config: {e}")

    def toggle_connection(self, instance):
        """Conecta/desconecta"""
        if self.controller and self.controller.connected:
            self.disconnect()
        else:
            self.show_ip_dialog()

    def show_ip_dialog(self):
        """Mostra dialog para digitar IP"""
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(20))
        content.add_widget(Label(text="IP da TV (ex: 192.168.1.128)"))

        ip_input = TextInput(
            text=self.get_saved_ip(), multiline=False, size_hint_y=None, height=dp(50)
        )
        content.add_widget(ip_input)

        btn_layout = BoxLayout(spacing=dp(10))
        btn_ok = Button(text="Conectar")
        btn_cancel = Button(text="Cancelar")
        btn_layout.add_widget(btn_ok)
        btn_layout.add_widget(btn_cancel)
        content.add_widget(btn_layout)

        popup = Popup(title="Conectar à TV", content=content, size_hint=(0.9, 0.5))

        def on_connect(btn):
            ip = ip_input.text.strip()
            if ip:
                self.save_config(ip)
                self.connect_to_tv(ip)
            popup.dismiss()

        def on_cancel(btn):
            popup.dismiss()

        btn_ok.bind(on_press=on_connect)
        btn_cancel.bind(on_press=on_cancel)
        popup.open()

    def get_saved_ip(self):
        try:
            if self.store.exists("config"):
                return self.store.get("config").get("ip", "")
        except Exception:
            Logger.exception("TVRemote: erro ao ler o IP salvo")
        return DEFAULT_TV_IP

    def _run_background(self, fn, on_success, operation_name, on_error=None):
        """Executa I/O de rede fora da thread da interface."""

        def worker():
            try:
                result = fn()
            except Exception as exc:
                Logger.exception(f"TVRemote: {operation_name} falhou: {exc}")
                if on_error:
                    Clock.schedule_once(lambda dt, error=exc: on_error(error), 0)
                else:
                    message = f"{operation_name}: {exc}"
                    Clock.schedule_once(lambda dt, msg=message: self.connection_failed(msg), 0)
            else:
                Clock.schedule_once(lambda dt: on_success(result), 0)

        threading.Thread(target=worker, name=f"tv-{operation_name}", daemon=True).start()

    def connect_to_tv(self, ip):
        """Tenta primeiro a conexão com certificado já pareado; se não houver, pareia."""
        if self.controller:
            try:
                self.controller.close()
            except Exception:
                Logger.exception("TVRemote: erro ao fechar conexão anterior")
        controller = AndroidTVController(
            ip,
            self.user_data_dir,
            on_invalid_auth=lambda: Clock.schedule_once(
                lambda dt: self._handle_reconnect_auth_failure(controller), 0
            ),
        )
        self.controller = controller
        self.status_label.text = "Conectando via Android TV Remote..."
        self.status_label.color = (1, 0.8, 0.2, 1)
        self.btn_connect.disabled = True

        def success(_):
            self.connected()

        def handle_connection_error(exc):
            if is_pairing_required(exc):
                Logger.info("TVRemote: credenciais recusadas; iniciando pareamento")
                self.status_label.text = "Pareamento necessário"
                self.start_pairing()
                return
            self.connection_failed(f"Não foi possível conectar à TV: {exc}")

        self._run_background(
            controller.connect,
            success,
            "Conexão",
            on_error=handle_connection_error,
        )

    def _handle_reconnect_auth_failure(self, controller):
        if self.controller is not controller:
            return
        self.connection_failed(None)
        self.status_label.text = "Pareamento necessário"
        self.show_error(
            "A TV recusou as credenciais salvas. Toque em Conectar para parear novamente."
        )

    def start_pairing(self):
        if not self.controller:
            self.show_error("Informe primeiro o IP da TV.")
            return
        self.status_label.text = "Solicitando pareamento na TV..."
        self.btn_connect.disabled = True

        def ready(_):
            self.btn_connect.disabled = False
            self.show_pairing_code_dialog("Código exibido na TV")

        self._run_background(self.controller.start_pairing, ready, "Início do pareamento")

    def show_pairing_code_dialog(self, msg):
        """Pede o código mostrado na TV e finaliza o pareamento seguro."""
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(20))
        content.add_widget(Label(text=f"{msg}\nDigite o código exibido na TV:"))
        code_input = TextInput(
            multiline=False, size_hint_y=None, height=dp(50), halign="center", font_size=dp(24)
        )
        content.add_widget(code_input)
        btn_layout = BoxLayout(spacing=dp(10))
        btn_ok, btn_cancel = Button(text="Confirmar"), Button(text="Cancelar")
        btn_layout.add_widget(btn_ok)
        btn_layout.add_widget(btn_cancel)
        content.add_widget(btn_layout)
        popup = Popup(title="Pareamento Android TV", content=content, size_hint=(0.9, 0.5))

        def on_confirm(_):
            code = code_input.text.strip()
            if not code:
                self.show_error("Digite o código que aparece na TV.")
                return
            popup.dismiss()
            self.status_label.text = "Confirmando pareamento..."
            self.btn_connect.disabled = True
            self._run_background(
                lambda: self.controller.finish_pairing(code),
                lambda result: self.connected(),
                "Confirmação do pareamento",
            )

        def on_cancel(_):
            popup.dismiss()
            self.connection_failed("Pareamento cancelado.")

        btn_ok.bind(on_press=on_confirm)
        btn_cancel.bind(on_press=on_cancel)
        popup.open()

    def connected(self):
        self.status_label.text = "Conectado via Android TV Remote ✓"
        self.status_label.color = (0.2, 0.8, 0.3, 1)
        self.btn_connect.text = "Desconectar"
        self.btn_connect.background_color = (0.8, 0.3, 0.3, 1)
        self.btn_connect.disabled = False

    def connection_failed(self, msg):
        self.status_label.text = "Desconectado"
        self.status_label.color = (1, 0.3, 0.3, 1)
        self.btn_connect.text = "Conectar"
        self.btn_connect.background_color = (0.2, 0.6, 0.9, 1)
        self.btn_connect.disabled = False
        if msg:
            self.show_error(msg)

    def disconnect(self):
        if self.controller:
            try:
                self.controller.close()
            except Exception as exc:
                Logger.exception(f"TVRemote: erro ao desconectar: {exc}")
            self.controller = None
        self.status_label.text = "Desconectado"
        self.status_label.color = (1, 0.3, 0.3, 1)
        self.btn_connect.text = "Conectar"
        self.btn_connect.background_color = (0.2, 0.6, 0.9, 1)
        self.btn_connect.disabled = False

    def send_key(self, key):
        controller = self.controller
        if not controller or not controller.connected:
            self.show_error("Não conectado à TV. Conecte ou pareie primeiro.")
            return
        self._run_background(
            lambda: controller.send_key(key), lambda result: None, f"Comando {key}"
        )

    def show_error(self, msg):
        popup = Popup(title="Erro", content=Label(text=str(msg)), size_hint=(0.85, 0.35))
        popup.open()

    def on_stop(self):
        if self.controller:
            try:
                self.controller.close()
            except Exception:
                Logger.exception("TVRemote: erro ao fechar o controlador")


if __name__ == "__main__":
    TVRemoteApp().run()
