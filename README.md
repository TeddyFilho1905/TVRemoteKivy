# TV Remote Kivy

[![Build APK](https://github.com/TeddyFilho1905/TVRemoteKivy/actions/workflows/build.yml/badge.svg)](https://github.com/TeddyFilho1905/TVRemoteKivy/actions/workflows/build.yml)

Controle remoto para **Android TV / Google TV** desenvolvido em Python com interface **Kivy**, usando o **Android TV Remote Protocol v2** através da biblioteca `androidtvremote2`.

## Funcionalidades

- Conexão com a TV pelo endereço IP na rede local, com salvamento do último IP utilizado.
- Pareamento seguro por código de 6 caracteres hexadecimais exibido na TV.
- Reutilização do certificado TLS salvo para reconectar sem novo pareamento.
- Botões de navegação (setas e OK), voltar, Home e menu.
- Controle de volume (mais, menos e mudo), canais (mais e menos) e liga/desliga.
- Operações de rede executadas em threads separadas para não travar a interface.

## Status do projeto

- Os testes unitários cobrem a camada de protocolo (`tv_protocol.py`) sem precisar de uma TV física.
- O GitHub Actions compila automaticamente o APK de debug (workflow **Build APK**).
- O comportamento de pareamento e conexão em uma TV real pode variar conforme o modelo e a versão do Android TV.

## Estrutura do repositório

```text
.
├── .github/
│   └── workflows/
│       └── build.yml          # CI: testes rápidos e build do APK
├── scripts/
│   ├── check.sh               # mesmos checks usados localmente e no CI
│   └── check_build_config.py  # valida pins e configurações duplicadas
├── tests/
│   └── test_tv_protocol.py    # Testes unitários com TV simulada (FakeRemote)
├── buildozer.spec             # Configuração do empacotamento Android
├── main.py                    # Interface gráfica Kivy
├── pyproject.toml             # Configuração do Ruff
├── requirements.txt           # Dependências de runtime com versões fixas
├── requirements-dev.txt       # Dependências de desenvolvimento e lint
└── tv_protocol.py             # Adaptador do Android TV Remote Protocol v2
```

## Como rodar no computador

Pré-requisito: Python 3.11 ou superior.

```bash
python -m venv .venv
source .venv/bin/activate        # No Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Como rodar os testes e checks

Instale as dependências fixadas e execute o mesmo script usado no CI:

```bash
python -m pip install -r requirements-dev.txt
bash scripts/check.sh
```

O script verifica a consistência dos pins locais/Android, executa os testes unitários, compila os arquivos Python e roda Ruff. Os testes usam um cliente remoto simulado (`FakeRemote`) e diretórios temporários, sem contatar nenhuma TV nem gerar certificados reais.

## Build do APK Android

### Pelo GitHub Actions (recomendado)

O workflow **Build APK** roda em pull requests, em pushes para `main` e também pode ser disparado manualmente (aba **Actions → Build APK → Run workflow**). Os checks Python executam primeiro; o APK só é empacotado se eles passarem.

Para baixar o APK compilado:

1. Abra a aba **Actions** do repositório.
2. Entre na execução mais recente do **Build APK** (que terminou com sucesso).
3. Em **Artifacts**, baixe `tvremote-apk`.

### Localmente com Buildozer

Em um ambiente Linux com Android SDK e dependências nativas configurados, instale a mesma versão de Buildozer usada no CI:

```bash
python -m pip install "buildozer==1.6.0"
buildozer android debug
```

O APK gerado fica na pasta `bin/`. A configuração do pacote está em `buildozer.spec`; o commit do python-for-android, o NDK e as dependências de runtime estão fixados. Em uma instalação WSL existente, mantenha e reutilize o cache gerenciado em `~/.buildozer/`; localmente, Buildozer continua livre para provisionar componentes SDK ausentes. CI instala Android API 34 e Build Tools 36.0.0, aplicando `android.skip_update` apenas no checkout temporário do runner.

O build está configurado para `arm64-v8a`, conforme o dispositivo-alvo documentado. Dispositivos Android que aceitam apenas ARM de 32 bits não são suportados por este APK; o build `armeabi-v7a` depende de uma correção ainda não validada na compilação Android da dependência `cryptography`.

## Como parear e conectar na TV

1. Instale o APK no Android e conecte o telefone e a TV na **mesma rede Wi-Fi**.
2. Descubra o IP da TV nas configurações de rede do Android TV.
3. Abra o app, toque em **Conectar** e informe esse IP (exemplo de formato: `192.168.1.128` — use o IP real da sua TV).
4. No primeiro uso, aceite a solicitação na tela da TV e digite no app o **código hexadecimal de 6 caracteres** exibido (exemplo: `1A2B3C`).
5. Nas próximas vezes, o app tenta reutilizar a identidade TLS salva sem pedir novo pareamento.

Se a TV não estiver acessível, confira se ambos estão na mesma rede Wi-Fi e se a TV não está bloqueando tráfego local.

> **Segurança:** o arquivo `key.pem` é a chave privada do pareamento. Ele fica salvo apenas na área privada de dados do app e nunca deve ser compartilhado ou enviado ao GitHub (está protegido pelo `.gitignore`).

## Tecnologias

- Python 3.11+
- [Kivy](https://kivy.org/) (interface gráfica)
- [androidtvremote2](https://pypi.org/project/androidtvremote2/) (protocolo Android TV Remote v2)
- Buildozer (empacotamento Android)
- GitHub Actions (integração contínua)
