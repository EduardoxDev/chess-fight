# Servidor das partidas online

É ele que manda na partida: confere cada lance, controla o relógio e decide o resultado. Guarda as salas só na
memória, então **rode uma única máquina**, e saiba que reiniciar encerra as partidas abertas.

## Testar no seu computador

```powershell
pip install -r requirements.txt
python -m servidor
```

Em outra janela, abra o jogo apontando para ele (duas vezes, para jogar contra você mesmo; a segunda precisa de outra
pasta de dados):

```powershell
$env:CHESSFIGHT_SERVIDOR = "ws://127.0.0.1:8765"; python ChessFight.py
$env:CHESSFIGHT_SERVIDOR = "ws://127.0.0.1:8765"; $env:CHESSFIGHT_DADOS = "$env:TEMP\segundo"; python ChessFight.py
```

## Onde hospedar

Conferido nas páginas oficiais em 29/12/2026. Preços e limites mudam: confira de novo antes de assinar.

| | Fly.io (recomendado) | Render (grátis) | Google Cloud Run |
|---|---|---|---|
| Preço | cerca de US$ 2,19 por mês (menor máquina, 256 MB, preço padrão; o de São Paulo não está na página) | US$ 0 | franquia grátis, depois por uso |
| Dorme sem uso | não, com a configuração daqui | sim, após 15 min; acorda em cerca de 1 min | escala a zero; conexão aberta é cobrada como máquina ligada |
| WebSocket | sim | sim | sim, cada conexão dura no máximo 60 min |
| Pede cartão | para continuar depois do crédito inicial de US$ 1 | a página não diz; dá a entender que não | sim |
| São Paulo | sim | não (o mais perto é a Virgínia, EUA) | sim |
| Endereço de quem conecta | cabeçalho documentado (`Fly-Client-IP`) | não documentado: o limite de abuso fica sem garantia | |

Links: [preços do Fly](https://docs.fly.io/about/pricing), [plano grátis do Fly](https://docs.fly.io/about/free-plan),
[WebSocket no Fly](https://docs.fly.io/networking/websockets), [Render grátis](https://render.com/docs/free),
[regiões do Render](https://render.com/docs/regions), [WebSocket no Cloud Run](https://docs.cloud.google.com/run/docs/triggering/websockets),
[franquia do Google Cloud](https://docs.cloud.google.com/free/docs/free-cloud-features).

**Recomendação: Fly.io.** Fica em São Paulo, não dorme no meio de uma partida e diz como saber o endereço de quem
conecta. Custa pouco, mas não é de graça e pede cartão.

## Colocar no ar no Fly.io

Tudo na pasta do projeto, no PowerShell.

1. Instale a ferramenta: `powershell -Command "iwr https://fly.io/install.ps1 -useb | iex"` e abra o PowerShell de novo.
2. Crie a conta (vai abrir o navegador): `fly auth signup`
3. Escolha um nome, troque `app = "chessfight-online"` em `fly.toml` por ele e rode `fly apps create SEU-NOME`
4. Publique **uma** máquina: `fly deploy --ha=false` e depois `fly scale count 1`
5. Abra `https://SEU-NOME.fly.dev/saude` no navegador. Tem de aparecer `ok`.
6. Em `recursos/servidor.json`, ponha `{"url": "wss://SEU-NOME.fly.dev"}`
7. Atualize as dependências e gere o jogo: `.venv\Scripts\pip install -r requirements-dev.txt` e `.\gerar_exe.bat`
8. Teste com duas pessoas em redes diferentes antes de publicar o `dist\ChessFight.exe`.

Para desligar e parar de pagar: `fly apps destroy SEU-NOME`.

## Variáveis de ambiente

| Nome | Para quê |
|---|---|
| `PORT`, `HOST` | onde ouvir (8765, 0.0.0.0) |
| `CABECALHO_IP`, `SALTOS_PROXY` | atrás de um proxy: de qual cabeçalho tirar o endereço, contando do fim |
| `CERTIFICADO`, `CHAVE_TLS` | sem proxy cuidando da conexão cifrada, o próprio servidor cifra |
