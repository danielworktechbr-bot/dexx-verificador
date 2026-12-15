# DEXX Verificador 🛡️

**Confira antes de pagar, clicar ou confiar.**

Ferramenta brasileira, gratuita e aberta para o público geral verificar
sinais de golpe em link, Pix, boleto, número, conta e mensagem — e
consultar informação pública sobre uma pessoa antes de confiar.

> **Apoiamos mulheres a conhecer antes de confiar. Transparência não é
> invasão — é proteção: só informação pública, para você decidir com os
> olhos abertos.**

🌐 **Usar agora (sem instalar):**
https://muse.ai/s/verificador-de-golpe-rr6xt06xaxwixw1/bAPskv0CB9xwkIgpgZiPkPb7sOSj5U05F7Wtr3fcKD8

📸 Instagram: [@dexx.offsec](https://www.instagram.com/dexx.offsec/)

## O que ele verifica

- **Link / URL** — marca de banco fora do domínio oficial, domínio
  parecido com o original, encurtador, endereço IP, disfarce com `@`.
- **Pix copia e cola** — lê o nome do recebedor e o valor de dentro do
  código e confere o CRC: código adulterado é detectado.
- **Chave Pix** — tipo de chave, CPF com dígito verificador, chave
  aleatória sem nome conhecido.
- **Boleto** — linha digitável, banco emissor, valor, vencimento e
  dígitos verificadores; boleto adulterado acusa na conferência.
- **Número e conta nova** — DDD válido e região, celular ou fixo,
  padrão de número descartável, contradição com o estado que a pessoa
  diz ser, idade da conta informada, nome dito × nome que aparece no
  banco/Pix e a combinação contato novo + conta nova.
- **Mensagem de golpe** — urgência, pressão, segredo e pedido de
  pagamento imediato: os roteiros clássicos de falso familiar, falso
  suporte e falso investimento.
- **Print ou PDF** — envie a imagem da conversa ou o PDF do boleto: a
  leitura (OCR) acontece no próprio aparelho e o conteúdo é analisado
  pelo mesmo motor.
- **Processo por CPF ou nome** — abre a busca pública no
  [Jusbrasil](https://www.jusbrasil.com.br/) ou no
  [Escavador](https://www.escavador.com/) em outra aba, para ver se
  existe processo público e qual é. Processo público é informação
  pública; segredo de justiça não aparece. Aparecer em processo não é
  condenação — e cuidado com homônimos.

Cada verificação devolve um **score de risco de 0 a 100**, os **motivos
em português simples** e **o que fazer** em seguida.

## Privacidade e LGPD

- **Nada é guardado.** A análise roda no aparelho da pessoa; nenhum
  dado colado, digitado ou enviado em print/PDF sai do dispositivo nem
  é armazenado.
- **Só informação pública.** A ferramenta não promete nem acessa dado
  sigiloso: operadora e banco não divulgam data de ativação de número
  nem de abertura de conta de terceiros, e nenhuma consulta legítima
  entrega isso. O que ela faz é cruzar os sinais visíveis e as
  contradições — informação falsa aparece na contradição.
- Consultas externas (Jusbrasil, Escavador e fontes oficiais) só abrem
  na fonte, em outra aba, quando a pessoa clica.
- Dado público continua sendo dado pessoal perante a LGPD: use para se
  proteger, não para perseguir, expor ou constranger ninguém.

## Limite honesto

É uma heurística de sinais, **não uma garantia de segurança**. Score
baixo não prova que é seguro; score alto é motivo para parar e
conferir por outro canal. A confirmação final, antes de qualquer Pix,
é o **nome + instituição na tela do seu banco**.

## Como rodar o código

Requer Python 3.10+. Sem dependências externas (só biblioteca padrão).

```bash
git clone https://github.com/danielworktechbr-bot/dexx-verificador.git
cd dexx-verificador

# analisar um link, chave Pix, Pix copia e cola ou mensagem
python3 verificador.py "https://nubank-seguranca.xyz/login"

# analisar um texto inteiro (ex.: lido de um print)
python3 verificador.py --documento "texto da conversa..."

# rodar os testes (13 testes do motor)
python3 -m pytest tests -q
```

A página `index.html` é autossuficiente: abra no navegador ou sirva
com qualquer servidor estático. A leitura de print/PDF carrega
Tesseract.js e pdf.js de CDN; o arquivo em si nunca é enviado.

## Estrutura

```
dexx-verificador/
├── verificador.py            # motor de regras (Python, sem dependências)
├── index.html                # página do verificador (roda no aparelho)
├── tests/
│   └── test_verificador.py   # testes do motor
├── LICENSE                   # MIT
└── README.md
```

## Licença

[MIT](LICENSE) — use, copie e melhore. Se esta ferramenta proteger
alguém da sua família, ela já cumpriu o papel.

---

Feito por **Denner** ([@dexx.offsec](https://www.instagram.com/dexx.offsec/)) —
offensive security, eletrônica e automação na prática.
