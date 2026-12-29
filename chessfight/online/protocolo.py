"""O que o jogo e o servidor combinam entre si. Sem pygame e sem rede: os dois lados importam daqui.

Mudou o formato de alguma mensagem? Aumente PROTOCOLO, para o jogo antigo pedir atualização.
"""

import unicodedata

PROTOCOLO = 1

# sem 0/O, 1/I/L e sem as letras que soam parecidas ao telefone (B D P T V, M N, F S, C Z, G J)
ALFABETO = "ACEHJKRUWXY2345679"
TAMANHO_CODIGO = 6

PRAZO_VOLTA = 180  # segundos para quem caiu voltar antes de perder por abandono
ESPERA_AMIGO = 15 * 60  # o código de uma sala sem amigo vale por este tempo
PRIMEIRO_LANCE = 5 * 60  # sem nenhum lance neste tempo, a partida é cancelada
MAX_MENSAGEM = 1024  # bytes, do jogo para o servidor
MAX_NOME = 16

# limites por endereço
TENTATIVAS = 10  # códigos errados
SALAS_POR_ENDERECO = 10
JANELA_LIMITE = 10 * 60  # segundos


def limpar_nome(nome):
    """Só letras latinas, números e pontuação simples: o nome aparece na tela de outra pessoa."""
    if not isinstance(nome, str):
        return "Jogador"
    nome = unicodedata.normalize("NFC", nome[:200])
    bons = (c if (c.isalnum() and ord(c) < 0x250) or c in "._-" else " " if c.isspace() else "" for c in nome)
    return " ".join("".join(bons).split())[:MAX_NOME].strip() or "Jogador"


def normalizar_codigo(digitado):
    if not isinstance(digitado, str):
        return ""
    return "".join(c for c in digitado[:64].upper() if c.isalnum())
