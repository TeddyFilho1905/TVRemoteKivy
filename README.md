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
│       └── build.yml          # CI: compila o APK Android
├── tests/
│   └── test_tv_protocol.py    # Testes unitários com TV simulada (FakeRemote)
├── buildozer.spec             # Configuração do empacotamento Android
├── main.py                    # Interface gráfica Kivy
├── requirements.txt           # Dependências Python para rodar localmente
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

## Como rodar os testes

Com as dependências instaladas (ou apenas `pip install androidtvremote2`):

```bash
python -m unittest discover -s tests -v
python -m py_compile main.py tv_protocol.py tests/test_tv_protocol.py
```

Os testes usam um cliente remoto simulado (`FakeRemote`) e diretórios temporários, sem contatar nenhuma TV nem gerar certificados reais.

## Build do APK Android

### Pelo GitHub Actions (recomendado)

O workflow **Build APK** roda automaticamente a cada push e também pode ser disparado manualmente (aba **Actions → Build APK → Run workflow**).

Para baixar o APK compilado:

1. Abra a aba **Actions** do repositório.
2. Entre na execução mais recente do **Build APK** (que terminou com sucesso).
3. Em **Artifacts**, baixe `tvremote-apk`.

### Localmente com Buildozer

Em um ambiente com Buildozer, Android SDK e NDK configurados:

```bash
buildozer android debug
```

O APK gerado fica na pasta `bin/`. A configuração do pacote está em `buildozer.spec`.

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
