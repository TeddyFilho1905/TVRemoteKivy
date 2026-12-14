# TV Remote Kivy - Controle Remoto para Android TV

Versão Python/Kivy do app de controle remoto para Philips Android TV (baseado no POP original).

## 📱 Funcionalidades

- ✅ Pareamento via código de 4 dígitos (porta 8009)
- ✅ Controle completo: Navegação, OK, Voltar, Home, Menu
- ✅ Volume: +, -, Mute
- ✅ Canais: +, -
- ✅ Apps rápidos: Netflix, YouTube, Prime Video, Disney+
- ✅ Power (Liga/Desliga)
- ✅ Configurações: IP da TV, auto-conectar, feedback tátil
- ✅ Persistência de configurações (JSONStore)

## 🛠️ Requisitos para Build

### Opção 1: Linux/WSL (Recomendado para Buildozer)

```bash
# Ubuntu/WSL2
sudo apt update && sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev automake

# Instalar buildozer
pip3 install --user buildozer

# Adicionar ao PATH
echo 'export PATH=$PATH:$HOME/.local/bin' >> ~/.bashrc
source ~/.bashrc

# Build
cd TVRemoteKivy
buildozer -v android debug
```

### Opção 2: Docker (Mais fácil, sem instalar dependências)

```bash
# Build usando Docker
docker run --rm -v $(pwd):/home/user/app -w /home/user/app kivy/buildozer android debug
```

### Opção 3: GitHub Actions (Build na nuvem)

Crie `.github/workflows/build.yml`:

```yaml
name: Build APK
on: [push, workflow_dispatch]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build with Buildozer
        uses: kivy/buildozer-action@v1
        with:
          workdir: TVRemoteKivy
      - name: Upload APK
        uses: actions/upload-artifact@v4
        with:
          name: tvremote-apk
          path: TVRemoteKivy/bin/*.apk
```

## 🚀 Como usar o APK

1. Instale o APK no celular Android
2. Abra o app "TV Remote"
3. Toque em **Conectar** → digite o IP da TV (ex: `192.168.1.128`)
4. Digite o código de 4 dígitos que aparece na TV
5. Pronto! Use os botões na tela

## 🔧 Como encontrar o IP da TV

- **Pela TV**: Configurações → Rede → Status da rede
- **Pelo roteador**: Lista de dispositivos DHCP → procure "Philips" ou "Android TV"
- **Pelo app** (após pareado): Configurações → IP da TV

## 📋 Baseado no POP original

Este app replica a funcionalidade do script Python `controle_tv.py` do POP:
- **POP**: Controlar a TV Philips Android pelo PC (Windows)
- **Método**: API DIAL/REST nas portas 8008 (comandos) e 8009 (pareamento)

## 📂 Estrutura do Projeto

```
TVRemoteKivy/
├── main.py           # App principal (Kivy)
├── buildozer.spec    # Configuração do Buildozer
├── README.md         # Este arquivo
└── bin/              # APK gerado (após build)
```

## 🐛 Solução de Problemas

| Problema | Solução |
|----------|---------|
| "TV não encontrada" | Verifique IP, mesma rede Wi-Fi, TV ligada |
| Código não aparece | Tela da TV deve estar ligada; cancele e tente novamente |
| Build falha no Windows | Use WSL2, Docker ou GitHub Actions |
| App fecha ao abrir | Verifique `logcat` via `adb logcat` |

## 📄 Licença

Uso pessoal. Baseado em engenharia reversa da API DIAL/REST da Philips Android TV.