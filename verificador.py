"""Verificador de link, Pix e URL — protótipo (motor de regras, sem guardar dados).

Heurística honesta: aponta sinais de risco e explica cada motivo em português
simples. Não garante que algo é seguro — a confirmação final é sempre no
aplicativo do banco, conferindo nome e instituição de quem recebe.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import urlparse

# marca -> domínios oficiais conhecidos (conferir antes de publicar)
MARCAS = {
    "nubank": ["nubank.com.br"],
    "itau": ["itau.com.br"],
    "bradesco": ["bradesco.com.br"],
    "santander": ["santander.com.br"],
    "caixa": ["caixa.gov.br"],
    "bancodobrasil": ["bb.com.br"],
    "correios": ["correios.com.br"],
    "mercadolivre": ["mercadolivre.com.br"],
    "mercadopago": ["mercadopago.com.br"],
    "amazon": ["amazon.com.br"],
    "netflix": ["netflix.com"],
    "gov": ["gov.br"],
    "receita": ["gov.br"],
    "detran": ["gov.br"],
    "pix": ["bcb.gov.br"],
}
ENCURTADORES = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
                "cutt.ly", "rebrand.ly", "encurtador.dev", "abre.ai", "shre.ink"}
TLD_SUSPEITOS = {".xyz", ".top", ".click", ".buzz", ".online", ".site",
                 ".live", ".shop", ".fun", ".icu", ".monster", ".quest"}
PALAVRAS_URGENCIA = ["urgente", "agora", "imediato", "ultima chance",
                     "última chance", "conta bloqueada", "conta sera bloqueada",
                     "conta será bloqueada", "regularize", "evite o bloqueio",
                     "premio", "prêmio", "voce ganhou", "você ganhou",
                     "taxa de liberacao", "taxa de liberação", "pague a taxa"]
PALAVRAS_CAMINHO = ["login", "senha", "pix", "bonus", "bônus", "premio",
                    "prêmio", "atualizar-cadastro", "verificar-conta",
                    "desbloquear", "regularizar"]


@dataclass
class Resultado:
    tipo: str
    score: int = 0
    motivos: list[str] = field(default_factory=list)
    detalhes: dict = field(default_factory=dict)

    @property
    def nivel(self) -> str:
        if self.score >= 60:
            return "risco alto"
        if self.score >= 30:
            return "atenção"
        return "sem sinais fortes"

    @property
    def acao(self) -> str:
        if self.score >= 60:
            return ("Não pague e não clique. Confirme por outro canal "
                    "(ligue para o número oficial ou fale com a pessoa por "
                    "um número que você já conhece). Se já pagou, conteste "
                    "no aplicativo do banco agora.")
        if self.score >= 30:
            return ("Pause antes de pagar. Confira no aplicativo do banco "
                    "o nome e a instituição de quem vai receber e confirme "
                    "por outro canal.")
        return ("Nenhum sinal forte encontrado, mas isso não é garantia. "
                "Antes de confirmar, confira nome e instituição de quem "
                "recebe na tela do seu banco.")


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto)
                   if not unicodedata.combining(c))


def _registravel(host: str) -> str:
    partes = host.split(".")
    if host.endswith(".br") and len(partes) >= 3:
        return ".".join(partes[-3:])
    return ".".join(partes[-2:]) if len(partes) >= 2 else host


def analisar_url(entrada: str) -> Resultado:
    texto = entrada.strip()
    url = texto if "://" in texto else "https://" + texto
    p = urlparse(url)
    host = (p.hostname or "").lower()
    r = Resultado(tipo="link/URL")
    if not host or "." not in host:
        r.score = 50
        r.motivos.append("O endereço está incompleto ou mal formado.")
        return r
    dominio = _registravel(host)
    r.detalhes["dominio"] = dominio

    if p.scheme == "http":
        r.score += 15
        r.motivos.append("O link usa http, sem a proteção do https.")
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        r.score += 40
        r.motivos.append("O endereço é um número (IP), não o nome de uma empresa.")
    if "xn--" in host:
        r.score += 35
        r.motivos.append("O domínio usa caracteres disfarçados (punycode), "
                         "truque comum para imitar site conhecido.")
    if dominio in ENCURTADORES:
        r.score += 25
        r.motivos.append("É um link encurtado: não dá para ver para onde ele leva.")
    if any(dominio.endswith(t) for t in TLD_SUSPEITOS):
        r.score += 15
        r.motivos.append("O final do domínio é de um tipo muito usado em golpes.")
    if host.count(".") >= 4:
        r.score += 15
        r.motivos.append("O endereço tem subdomínios demais, para esconder o domínio real.")
    rotulo = dominio.split(".")[0]
    if rotulo.count("-") >= 2 or sum(c.isdigit() for c in rotulo) >= 3:
        r.score += 15
        r.motivos.append("O nome do domínio mistura hífens e números, padrão de site falso.")
    if "@" in url.split("://", 1)[1].split("/")[0]:
        r.score += 30
        r.motivos.append("O link usa @ para disfarçar o destino real.")

    host_limpo = _sem_acento(host).replace("-", "")
    for marca, oficiais in MARCAS.items():
        if marca in host_limpo and not any(
                dominio == o or dominio.endswith("." + o) for o in oficiais):
            r.score += 45
            r.motivos.append(
                f"O endereço cita “{marca}”, mas não é o domínio oficial "
                f"({', '.join(oficiais)}).")
            break

    caminho = _sem_acento((p.path + "?" + p.query).lower())
    achadas = [w for w in PALAVRAS_CAMINHO if _sem_acento(w) in caminho]
    if achadas:
        r.score += 10
        r.motivos.append("O caminho do link fala em " +
                         ", ".join(sorted(set(achadas))[:3]) +
                         " — isca comum de página falsa.")
    r.score = min(r.score, 100)
    return r


def _crc16(payload: str) -> str:
    crc = 0xFFFF
    for b in payload.encode():
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def _tlv(texto: str) -> dict:
    campos, i = {}, 0
    while i + 4 <= len(texto):
        tag, tam = texto[i:i + 2], texto[i + 2:i + 4]
        if not tam.isdigit():
            break
        tam = int(tam)
        campos[tag] = texto[i + 4:i + 4 + tam]
        i += 4 + tam
    return campos


def analisar_pix_copia_e_cola(entrada: str) -> Resultado:
    texto = entrada.strip()
    r = Resultado(tipo="Pix copia e cola")
    campos = _tlv(texto)
    if campos.get("00") != "01" or "26" not in campos:
        r.score = 60
        r.motivos.append("O código não segue o padrão do Pix copia e cola.")
        return r
    mai = _tlv(campos["26"])
    if mai.get("00", "").lower() != "br.gov.bcb.pix":
        r.score += 50
        r.motivos.append("O código não se identifica como Pix do Banco Central.")
    base, _, crc_informado = texto.rpartition("6304")
    if not crc_informado or _crc16(base + "6304") != crc_informado.upper():
        r.score += 50
        r.motivos.append("O código de conferência (CRC) não bate: o código "
                         "foi alterado ou montado errado.")
    r.detalhes["recebedor"] = campos.get("59", "").strip()
    r.detalhes["cidade"] = campos.get("60", "").strip()
    if campos.get("54"):
        r.detalhes["valor"] = campos["54"]
    if not r.detalhes["recebedor"]:
        r.score += 20
        r.motivos.append("O código não traz o nome de quem recebe.")
    else:
        r.motivos.append(
            f"Quem recebe, segundo o código: {r.detalhes['recebedor']}"
            + (f" ({r.detalhes['cidade']})" if r.detalhes["cidade"] else "")
            + ". Confira se é exatamente quem você espera.")
    r.score = min(r.score, 100)
    return r


def _cpf_valido(d: str) -> bool:
    if len(d) != 11 or len(set(d)) == 1:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10) % 11 % 10 != int(d[n]):
            return False
    return True


def analisar_chave_pix(entrada: str) -> Resultado:
    texto = entrada.strip()
    r = Resultado(tipo="chave Pix")
    digitos = re.sub(r"\D", "", texto)
    if re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", texto):
        r.score += 20
        r.motivos.append("É uma chave aleatória: ela não mostra quem recebe. "
                         "Confira nome e instituição na tela do banco antes "
                         "de confirmar.")
    elif "@" in texto:
        r.detalhes["formato"] = "e-mail"
        r.motivos.append("Chave de e-mail. Confira se o nome que aparece no "
                         "banco é de quem você espera.")
    elif len(digitos) == 11 and _cpf_valido(digitos):
        r.detalhes["formato"] = "CPF"
        r.motivos.append("Chave de CPF válido. Mesmo assim, confira o nome "
                         "do recebedor no banco.")
    elif len(digitos) in (10, 11, 13):
        r.detalhes["formato"] = "telefone"
        r.motivos.append("Chave de telefone. Se o pedido veio por mensagem, "
                         "ligue para o número que você já conhece antes de pagar.")
    else:
        r.score += 40
        r.motivos.append("Não reconheci o formato dessa chave. Não pague sem "
                         "confirmar com quem pediu, por outro canal.")
    return r


def analisar_texto(entrada: str) -> Resultado:
    r = Resultado(tipo="mensagem")
    baixo = _sem_acento(entrada.lower())
    achadas = [p for p in PALAVRAS_URGENCIA if _sem_acento(p) in baixo]
    if achadas:
        r.score += min(15 * len(achadas), 45)
        r.motivos.append("A mensagem usa pressão e urgência (“" +
                         "”, “".join(achadas[:3]) +
                         "”), o truque mais comum para fazer você pagar sem pensar.")
    if re.search(r"https?://|www\.", entrada):
        r.score += 10
        r.motivos.append("A mensagem traz um link. Não clique: abra o "
                         "aplicativo oficial por conta própria.")
    if not r.motivos:
        r.motivos.append("Nenhuma palavra de pressão encontrada no texto.")
    r.score = min(r.score, 100)
    return r


def extrair_de_texto(texto: str) -> dict:
    """Extrai link, chave Pix, Pix copia e cola e valores de um texto.

    Serve para o texto lido de um print (OCR) ou de um PDF: a leitura
    acontece no aparelho da pessoa e só o texto extraído passa por aqui.
    Nada é guardado.
    """
    bruto = texto or ""
    # OCR/PDF quebram o Pix copia e cola em linhas. Procura do 000201 até
    # o CRC (6304 + 4 hex) e testa duas reconstruções: tirar só as quebras
    # de linha (preserva espaços do nome) e tirar todo o espaço. Fica a
    # que passar na conferência de CRC; se nenhuma passar, fica a primeira
    # para o motor apontar o problema.
    pix = []
    for m in re.finditer(r"000201", bruto):
        fim = re.search(r"6304[0-9A-Fa-f]{4}", bruto[m.start():])
        if not fim:
            continue
        trecho = bruto[m.start():m.start() + fim.end()]
        variantes = [re.sub(r"[\r\n\t]+", "", trecho).strip(),
                     re.sub(r"\s+", "", trecho)]
        escolhido = variantes[0]
        for v in variantes:
            base, _, crc = v.rpartition("6304")
            if crc and _crc16(base + "6304") == crc.upper():
                escolhido = v
                break
        if escolhido not in pix:
            pix.append(escolhido)

    links = []
    for m in re.finditer(r"https?://[^\s<>()\[\]\"']+|www\.[^\s<>()\[\]\"']+",
                         bruto, flags=re.I):
        link = m.group(0).rstrip(".,;:!?")
        if link not in links:
            links.append(link)

    chaves = []
    for padrao in (r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                   r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
                   r"[\w.+-]+@[\w-]+\.[\w.-]+",
                   r"\d{3}\.\d{3}\.\d{3}-\d{2}",
                   r"\+55\s?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}"):
        for m in re.finditer(padrao, bruto):
            chave = m.group(0)
            if chave not in chaves and not any(chave in p for p in pix):
                chaves.append(chave)

    valores = []
    for m in re.finditer(r"R\$\s?\d{1,3}(?:\.\d{3})*,\d{2}", bruto):
        if m.group(0) not in valores:
            valores.append(m.group(0))

    return {"links": links, "chaves_pix": chaves,
            "pix_copia_e_cola": pix, "valores": valores}


def analisar_documento(texto: str) -> Resultado:
    """Analisa o texto lido de um print ou PDF com o motor existente.

    Combina a urgência da mensagem com a análise de cada link, chave e
    Pix copia e cola encontrados. O score é o maior sinal encontrado
    (não soma tudo, para não inflar), e cada motivo diz de onde veio.
    """
    extraido = extrair_de_texto(texto)
    r = Resultado(tipo="print/PDF", detalhes=extraido)

    base = analisar_texto(texto)
    r.score = base.score
    r.motivos.extend(base.motivos)

    for link in extraido["links"][:5]:
        parcial = analisar_url(link)
        r.score = max(r.score, parcial.score)
        r.motivos.extend(f"Link {link}: {m}" for m in parcial.motivos)
    for codigo in extraido["pix_copia_e_cola"][:3]:
        parcial = analisar_pix_copia_e_cola(codigo)
        r.score = max(r.score, parcial.score)
        r.motivos.extend(f"Pix copia e cola: {m}" for m in parcial.motivos)
        if parcial.detalhes.get("valor"):
            r.detalhes.setdefault("valores", []).append(
                "R$ " + parcial.detalhes["valor"].replace(".", ","))
    for chave in extraido["chaves_pix"][:5]:
        parcial = analisar_chave_pix(chave)
        r.score = max(r.score, parcial.score)
        r.motivos.extend(f"Chave {chave}: {m}" for m in parcial.motivos)

    if extraido["valores"]:
        r.motivos.append("Valor citado no documento: " +
                         ", ".join(extraido["valores"][:3]) +
                         ". Confira se é o valor que você esperava pagar.")
    if not any(extraido.values()):
        r.motivos.append("Não encontrei link, chave Pix nem valor no texto "
                         "lido. Confira o texto extraído abaixo — se a "
                         "leitura falhou, cole o conteúdo manualmente.")
    r.score = min(r.score, 100)
    return r


def analisar(entrada: str) -> Resultado:
    texto = (entrada or "").strip()
    if not texto:
        r = Resultado(tipo="vazio", score=0)
        r.motivos.append("Cole um link, uma chave Pix, um Pix copia e cola "
                         "ou a mensagem recebida.")
        return r
    if texto.startswith("000201"):
        return analisar_pix_copia_e_cola(texto)
    if re.search(r"https?://|www\.|\.[a-z]{2,}(/|$|\?)", texto) and " " not in texto:
        return analisar_url(texto)
    if " " not in texto and ("@" in texto or re.fullmatch(r"[\d.\-+() ]+", texto)
                             or re.fullmatch(r"[0-9a-fA-F-]{36}", texto)):
        return analisar_chave_pix(texto)
    return analisar_texto(texto)


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    if args and args[0] == "--documento":
        resultado = analisar_documento(" ".join(args[1:]))
    else:
        resultado = analisar(" ".join(args))
    print(f"Tipo: {resultado.tipo} | Risco: {resultado.score}/100 ({resultado.nivel})")
    for motivo in resultado.motivos:
        print(f"- {motivo}")
    print(f"Ação: {resultado.acao}")
