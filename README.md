# TV Remote Kivy — Android TV Remote Protocol v2

Este projeto mantém a interface Kivy e substitui a antiga tentativa REST em `:8008/:8009` pelo mesmo protocolo usado pelo controle Windows: Android TV Remote Protocol v2, via `androidtvremote2`.

## O que foi alterado

- Usa as portas padrão da biblioteca: 6466 para controle e 6467 para pareamento.
- Tenta conectar com o certificado/chave já autorizados; se a TV recusar a autenticação, inicia o pareamento.
- Salva `cert.pem` e `key.pem` no diretório privado de dados do aplicativo (`App.user_data_dir`), para reutilização após fechar e abrir o app.
- Executa operações de rede fora da thread de interface e mantém o loop asyncio do protocolo em uma thread dedicada.
- Traduz os comandos dos botões para os nomes Android reconhecidos pelo protocolo.
- Atualiza `buildozer.spec` com `androidtvremote2`, `aiofiles`, `cryptography` e `protobuf`.

## Testes locais

Com Python e `androidtvremote2` instalados:

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile main.py tv_protocol.py tests/test_tv_protocol.py
```

Os testes usam uma biblioteca remota simulada (`FakeRemote`): verificam chamadas, armazenamento de credenciais, pareamento, conexão e comandos, sem contatar uma TV.

## Compilar para Android

Em um ambiente com Buildozer, Android SDK e NDK configurados:

```bash
buildozer android debug
```

A compilação Android ainda precisa ser executada no ambiente de build com SDK/NDK. Este ambiente de análise não tem Buildozer/SDK/NDK configurados, portanto não foi possível produzir ou validar um APK aqui. A primeira compilação deve confirmar que as receitas Android disponíveis compilam `cryptography` e `protobuf` para a versão do Python-for-Android selecionada.

## Parear e conectar

1. Instale o APK no Android e mantenha o telefone e a TV na mesma rede local.
2. Abra o app, informe `192.168.1.128` (ou o IP atual da TV) e toque em **Conectar**.
3. No primeiro uso, confirme na TV que ela deve aceitar um novo controle; digite no app o código mostrado na TV.
4. Nos usos seguintes, o app tenta reutilizar a identidade TLS guardada e reconectar sem novo pareamento.

Se a TV não estiver acessível, confirme IP/rede e se o Android permite tráfego de rede local. Não compartilhe `key.pem`: trata-se da chave privada de pareamento.
