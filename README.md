# Quiz da Bússola Astrológica (R$ 47)

Funil para público frio: **anúncio → quiz "viagem astral" → vídeo de apresentação → carta → VSL → oferta**, que só aparece no pitch.
HTML estático, sem build, sem banco e sem senha no código.

## O que tem aqui

| Pasta | O que é |
| --- | --- |
| `site/` | o que vai para o ar: página, viagem 3D, imagens, texturas e sons |
| `videos/` | cópia de segurança da apresentação e da VSL. Não vai para o ar: quem entrega os vídeos é o player |
| `Dockerfile`, `nginx.conf` | publicação, no mesmo padrão das outras LPs |

## Colocar no ar

O domínio precisa ser um subdomínio de `crassusastrologo.com.br` (sugestão: `quiz.crassusastrologo.com.br`).
**Fora dele o pixel não dispara**, de propósito, para as prévias não sujarem os dados dos anúncios.

1. Apontar o DNS do subdomínio para o servidor.
2. Publicar esta pasta como aplicação Docker (contexto: raiz do projeto, porta `80`, verificação em `/health`).
3. Ativar o HTTPS e abrir a página.

```bash
docker build -t quiz-bussola .
docker run --rm -p 8080:80 quiz-bussola    # http://localhost:8080
```

Sem Docker, basta servir `site/` em qualquer hospedagem de arquivos.

## O que está ligado (tudo em `site/index.html`)

| O quê | Valor |
| --- | --- |
| Checkout Hotmart | `Q107238351O` (constante `CHECKOUT`); leva junto UTMs, `src` e `sck` |
| Pixel da Meta | `776532458708522` |
| Vídeo de apresentação | embed `10061f32-585b-4484-8c4a-3d98fd233bca` |
| VSL | embed `a1a203c9-7f3e-4a64-84a0-f2c93ca176cf` |
| Pitch | 209,7 s, contados pela página (`PITCH`). Se o pitch for ligado no painel do player, usar 210 s; vale o que chegar primeiro |
| Busca de cidade | Open-Meteo, sem chave |

Eventos do pixel: `PageView`, `InitiateCheckout` e os próprios do funil: `QuizInicio`, `QuizEtapa`, `QuizVideo`, `QuizResultado`, `VslAbre`, `VslInicio`, `Vsl25`, `Vsl50`, `Vsl75`, `VslPitch`, `VslFim`. A compra vem da Hotmart, não desta página.

## Testar

- `?zerar=1` recomeça do início (o progresso fica guardado por 60 dias no aparelho).
- Se o aparelho derrubar o 3D, o quiz segue com as fotos de `site/astros/` e tenta religar o 3D sozinho (até 3 vezes).
- `?ver=video` abre direto na apresentação, só em `localhost` e na prévia.

Músicas: "Way Up", "Shaman", "My Regrets" e "Talisman", JMHBM (Free Music Archive), CC BY 4.0, editadas. O crédito aparece na página e precisa continuar lá.
