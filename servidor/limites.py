"""Contadores que esquecem sozinhos. Ficam só na memória: nenhum endereço vai para disco."""


class Janela:
    """No máximo `maximo` registros por chave a cada `segundos`."""

    def __init__(self, maximo, segundos, hora):
        self.maximo, self.segundos, self.hora = maximo, segundos, hora
        self.quem = {}

    def recentes(self, chave):
        desde = self.hora() - self.segundos
        vivos = [t for t in self.quem.get(chave, ()) if t > desde]
        if vivos:
            self.quem[chave] = vivos
        else:
            self.quem.pop(chave, None)
        return len(vivos)

    def estourou(self, chave):
        return self.recentes(chave) >= self.maximo

    def registrar(self, chave):
        self.recentes(chave)
        self.quem.setdefault(chave, []).append(self.hora())

    def limpar(self):
        for chave in list(self.quem):
            self.recentes(chave)


class Balde:
    """Ritmo de mensagens de uma conexão: `taxa` por segundo, com folga de `rajada`."""

    def __init__(self, taxa, rajada, hora):
        self.taxa, self.rajada, self.hora = taxa, rajada, hora
        self.fichas, self.visto = rajada, hora()

    def gastar(self):
        agora = self.hora()
        self.fichas = min(self.rajada, self.fichas + (agora - self.visto) * self.taxa)
        self.visto = agora
        if self.fichas < 1:
            return False
        self.fichas -= 1
        return True
