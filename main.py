#!/usr/bin/env python3
"""
TV Remote App - Controle remoto simples para Philips Android TV
Baseado no POP: Controlar a TV Philips Android pelo PC (Windows)
"""

import json
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.storage.jsonstore import JsonStore
from kivy.clock import Clock
from kivy.logger import Logger
from kivy.metrics import dp

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    Logger.warning("TVRemote: requests não disponível, usando urllib")

import urllib.request

# Configurações
STORE_FILE = 'tv_remote_config.json'


class TVController:
    """Controla a comunicação com a Android TV via API REST/DIAL"""

    def __init__(self, ip_address):
        self.ip = ip_address
        self.base_url = f'http://{ip_address}:8008'
        self.pairing_url = f'http://{ip_address}:8009'
        self.session_token = None
        self.paired = False

    def _request(self, url, method='POST', data=None, timeout=3):
        """Faz requisição HTTP"""
        if REQUESTS_AVAILABLE:
            try:
                headers = {'Content-Type': 'application/json'}
                if self.session_token:
                    headers['Authorization'] = f'Bearer {self.session_token}'

                if method == 'POST':
                    resp = requests.post(url, json=data, headers=headers, timeout=timeout)
                else:
                    resp = requests.get(url, headers=headers, timeout=timeout)
                return resp.status_code == 200, resp.text
            except Exception as e:
                return False, str(e)
        else:
            # Fallback com urllib
            try:
                req_data = json.dumps(data).encode() if data else None
                headers = {'Content-Type': 'application/json'}
                if self.session_token:
                    headers['Authorization'] = f'Bearer {self.session_token}'

                req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return resp.status == 200, resp.read().decode()
            except Exception as e:
                return False, str(e)

    def check_connection(self):
        """Verifica se a TV está acessível"""
        success, _ = self._request(f'{self.base_url}/status', 'GET', timeout=2)
        return success

    def start_pairing(self):
        """Inicia processo de pareamento"""
        success, response = self._request(f'{self.pairing_url}/pair', 'POST', {})
        if success:
            try:
                data = json.loads(response)
                return True, data.get('message', 'Código exibido na TV')
            except:
                return True, 'Código exibido na TV'
        return False, response

    def submit_pairing_code(self, code):
        """Envia código de pareamento"""
        success, response = self._request(f'{self.pairing_url}/pair', 'POST', {'code': code})
        if success:
            try:
                data = json.loads(response)
                self.session_token = data.get('token')
                self.paired = True
                return True, data.get('message', 'Pareado com sucesso')
            except:
                self.paired = True
                return True, 'Pareado com sucesso'
        return False, response

    def send_key(self, key):
        """Envia tecla para a TV"""
        if not self.paired:
            return False, 'Não pareado'
        success, resp = self._request(f'{self.base_url}/keypress/{key}', 'POST', {})
        return success, resp


class TVRemoteApp(App):
    """App principal - tela única simples"""

    def build(self):
        self.title = 'TV Remote'
        self.controller = None
        self.store = JsonStore(STORE_FILE)

        # Layout principal
        main_layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))

        # Status bar
        status_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(50))
        self.status_label = Label(text='Desconectado', color=(1, 0.3, 0.3, 1), size_hint_x=0.7)
        self.ip_label = Label(text='IP: não configurado', size_hint_x=0.3, halign='right')
        status_layout.add_widget(self.status_label)
        status_layout.add_widget(self.ip_label)
        main_layout.add_widget(status_layout)

        # Scroll para o controle
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))

        # Botão Conectar/Desconectar
        self.btn_connect = Button(text='Conectar', size_hint_y=None, height=dp(50),
                                   background_color=(0.2, 0.6, 0.9, 1))
        self.btn_connect.bind(on_press=self.toggle_connection)
        content.add_widget(self.btn_connect)

        # Navegação (D-pad)
        content.add_widget(Label(text='Navegação', size_hint_y=None, height=dp(30), bold=True))

        nav_grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(200))

        nav_grid.add_widget(Label())
        btn_up = Button(text='▲', font_size=dp(24))
        btn_up.bind(on_press=lambda x: self.send_key('UP'))
        nav_grid.add_widget(btn_up)
        nav_grid.add_widget(Label())

        btn_left = Button(text='◀', font_size=dp(24))
        btn_left.bind(on_press=lambda x: self.send_key('LEFT'))
        nav_grid.add_widget(btn_left)

        btn_ok = Button(text='OK', font_size=dp(20), bold=True,
                         background_color=(0.2, 0.7, 0.3, 1))
        btn_ok.bind(on_press=lambda x: self.send_key('OK'))
        nav_grid.add_widget(btn_ok)

        btn_right = Button(text='▶', font_size=dp(24))
        btn_right.bind(on_press=lambda x: self.send_key('RIGHT'))
        nav_grid.add_widget(btn_right)

        nav_grid.add_widget(Label())
        btn_down = Button(text='▼', font_size=dp(24))
        btn_down.bind(on_press=lambda x: self.send_key('DOWN'))
        nav_grid.add_widget(btn_down)
        nav_grid.add_widget(Label())

        content.add_widget(nav_grid)

        # Botões de ação
        content.add_widget(Label(text='Ações', size_hint_y=None, height=dp(30), bold=True))

        action_grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(120))

        btn_back = Button(text='⬅ Voltar')
        btn_back.bind(on_press=lambda x: self.send_key('BACK'))
        action_grid.add_widget(btn_back)

        btn_home = Button(text='🏠 Home', background_color=(0.3, 0.5, 0.8, 1))
        btn_home.bind(on_press=lambda x: self.send_key('HOME'))
        action_grid.add_widget(btn_home)

        btn_menu = Button(text='☰ Menu')
        btn_menu.bind(on_press=lambda x: self.send_key('MENU'))
        action_grid.add_widget(btn_menu)

        content.add_widget(action_grid)

        # Volume e Canal
        content.add_widget(Label(text='Volume / Canal', size_hint_y=None, height=dp(30), bold=True))

        vol_grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(160))

        btn_vol_up = Button(text='🔊+\nVol +')
        btn_vol_up.bind(on_press=lambda x: self.send_key('VOLUME_UP'))
        vol_grid.add_widget(btn_vol_up)

        btn_ch_up = Button(text='CH+')
        btn_ch_up.bind(on_press=lambda x: self.send_key('CHANNEL_UP'))
        vol_grid.add_widget(btn_ch_up)

        btn_mute = Button(text='🔇\nMute', background_color=(0.8, 0.3, 0.3, 1))
        btn_mute.bind(on_press=lambda x: self.send_key('VOLUME_MUTE'))
        vol_grid.add_widget(btn_mute)

        btn_vol_down = Button(text='🔊-\nVol -')
        btn_vol_down.bind(on_press=lambda x: self.send_key('VOLUME_DOWN'))
        vol_grid.add_widget(btn_vol_down)

        btn_ch_down = Button(text='CH-')
        btn_ch_down.bind(on_press=lambda x: self.send_key('CHANNEL_DOWN'))
        vol_grid.add_widget(btn_ch_down)

        content.add_widget(vol_grid)

        # Power
        btn_power = Button(text='⏻ POWER', size_hint_y=None, height=dp(60),
                            background_color=(0.9, 0.2, 0.2, 1), font_size=dp(24), bold=True)
        btn_power.bind(on_press=lambda x: self.send_key('POWER'))
        content.add_widget(btn_power)

        scroll.add_widget(content)
        main_layout.add_widget(scroll)

        # Carrega IP salvo
        self.load_config()

        return main_layout

    def load_config(self):
        """Carrega IP salvo"""
        try:
            if self.store.exists('config'):
                config = self.store.get('config')
                self.ip_label.text = f'IP: {config.get("ip", "não configurado")}'
        except:
            pass

    def save_config(self, ip):
        """Salva IP"""
        try:
            self.store.put('config', ip=ip)
            self.ip_label.text = f'IP: {ip}'
        except Exception as e:
            Logger.error(f'TVRemote: Erro ao salvar config: {e}')

    def toggle_connection(self, instance):
        """Conecta/desconecta"""
        if self.controller and self.controller.paired:
            self.disconnect()
        else:
            self.show_ip_dialog()

    def show_ip_dialog(self):
        """Mostra dialog para digitar IP"""
        content = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(20))
        content.add_widget(Label(text='IP da TV (ex: 192.168.1.128)'))

        ip_input = TextInput(text=self.get_saved_ip(), multiline=False, size_hint_y=None, height=dp(50))
        content.add_widget(ip_input)

        btn_layout = BoxLayout(spacing=dp(10))
        btn_ok = Button(text='Conectar')
        btn_cancel = Button(text='Cancelar')
        btn_layout.add_widget(btn_ok)
        btn_layout.add_widget(btn_cancel)
        content.add_widget(btn_layout)

        popup = Popup(title='Conectar à TV', content=content, size_hint=(0.9, 0.5))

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
            if self.store.exists('config'):
                return self.store.get('config').get('ip', '')
        except:
            pass
        return ''

    def connect_to_tv(self, ip):
        """Conecta à TV"""
        self.controller = TVController(ip)
        self.status_label.text = 'Conectando...'
        self.status_label.color = (1, 0.8, 0.2, 1)
        self.btn_connect.disabled = True

        def check_and_pair(dt):
            if self.controller.check_connection():
                self.status_label.text = 'TV encontrada - Pareando...'
                success, msg = self.controller.start_pairing()
                if success:
                    self.show_pairing_code_dialog(msg)
                else:
                    self.connection_failed(f'Erro no pareamento: {msg}')
            else:
                self.connection_failed('TV não encontrada. Verifique IP e rede.')

        Clock.schedule_once(check_and_pair, 0.5)

    def show_pairing_code_dialog(self, msg):
        """Mostra dialog para digitar código de pareamento"""
        content = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(20))
        content.add_widget(Label(text=f'{msg}\nDigite o código de 4 dígitos:'))

        code_input = TextInput(multiline=False, size_hint_y=None, height=dp(50),
                                input_filter='int', halign='center', font_size=dp(24))
        content.add_widget(code_input)

        btn_layout = BoxLayout(spacing=dp(10))
        btn_ok = Button(text='Confirmar')
        btn_cancel = Button(text='Cancelar')
        btn_layout.add_widget(btn_ok)
        btn_layout.add_widget(btn_cancel)
        content.add_widget(btn_layout)

        popup = Popup(title='Pareamento', content=content, size_hint=(0.9, 0.5))

        def on_confirm(btn):
            code = code_input.text.strip()
            if len(code) == 4:
                success, msg = self.controller.submit_pairing_code(code)
                if success:
                    self.connected()
                else:
                    self.show_error(f'Falha no pareamento: {msg}')
            else:
                self.show_error('Código deve ter 4 dígitos')
            popup.dismiss()

        def on_cancel(btn):
            self.disconnect()
            popup.dismiss()

        btn_ok.bind(on_press=on_confirm)
        btn_cancel.bind(on_press=on_cancel)
        popup.open()

    def connected(self):
        """Callback quando conectado"""
        self.status_label.text = 'Conectado ✓'
        self.status_label.color = (0.2, 0.8, 0.3, 1)
        self.btn_connect.text = 'Desconectar'
        self.btn_connect.background_color = (0.8, 0.3, 0.3, 1)
        self.btn_connect.disabled = False

    def connection_failed(self, msg):
        """Callback quando falha conexão"""
        self.status_label.text = 'Desconectado'
        self.status_label.color = (1, 0.3, 0.3, 1)
        self.btn_connect.text = 'Conectar'
        self.btn_connect.background_color = (0.2, 0.6, 0.9, 1)
        self.btn_connect.disabled = False
        self.show_error(msg)

    def disconnect(self):
        """Desconecta"""
        if self.controller:
            self.controller.paired = False
            self.controller.session_token = None
        self.status_label.text = 'Desconectado'
        self.status_label.color = (1, 0.3, 0.3, 1)
        self.btn_connect.text = 'Conectar'
        self.btn_connect.background_color = (0.2, 0.6, 0.9, 1)

    def send_key(self, key):
        """Envia tecla"""
        if self.controller and self.controller.paired:
            threading.Thread(target=self._send_key_thread, args=(key,), daemon=True).start()
        else:
            self.show_error('Não conectado à TV')

    def _send_key_thread(self, key):
        success, resp = self.controller.send_key(key)
        if not success:
            Clock.schedule_once(lambda dt: self.show_error(f'Erro: {resp}'), 0)

    def show_error(self, msg):
        """Mostra erro em popup"""
        popup = Popup(title='Erro', content=Label(text=msg), size_hint=(0.8, 0.3))
        popup.open()


if __name__ == '__main__':
    TVRemoteApp().run()