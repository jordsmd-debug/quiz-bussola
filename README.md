# Quiz da Bússola Astrológica (R$ 47)

Funil para público frio: **anúncio → quiz "viagem astral" → vídeo de apresentação → carta → VSL → oferta**, que só aparece no pitch.
A página é HTML pronto. Um servidor pequeno em Python entrega o site e guarda até onde cada pessoa foi, no painel `/painel`. Sem senha no código.

## O que tem aqui

| Pasta | O que é |
| --- | --- |
| `site/` | o que vai para o ar: página, viagem 3D, imagens, texturas e sons |
| `videos/` | cópia de segurança da apresentação e da VSL. Não vai para o ar: quem entrega os vídeos é o player |
| `painel/` | recebe as etapas, mostra o painel e envia os eventos à Meta pelo servidor |
| `Dockerfile`, `docker-compose.exemplo.yml` | publicação |

## Colocar no ar

O domínio precisa ser um subdomínio de `crassusastrologo.com.br` (sugestão: `quiz.crassusastrologo.com.br`).
**Fora dele o pixel não dispara**, de propósito, para as prévias não sujarem os dados dos anúncios.

1. Apontar o DNS do subdomínio para o servidor.
2. Publicar esta pasta como aplicação Docker (contexto: raiz do projeto, porta `80`, verificação em `/health`). O `docker-compose.exemplo.yml` já vem no padrão Traefik das outras páginas.
3. Definir no servidor as variáveis abaixo e **manter o volume `/app/dados`**, senão os números somem a cada atualização.
4. Ativar o HTTPS e abrir a página e o `/painel`.

| Variável | Para quê |
| --- | --- |
| `PAINEL_SENHA` | obrigatória para o painel abrir, com 10 letras ou mais. Sem ela o quiz funciona, só o painel fica fechado |
| `PAINEL_USUARIO` | opcional, padrão `crassus` |
| `META_TOKEN` | opcional. Chave da API de Conversões (Gerenciador de Eventos, Configurações, Gerar token de acesso). Liga o envio pelo servidor |
| `META_TESTE` | opcional. Código da aba "Testar eventos"; tirar depois do teste |
| `RETENCAO_DIAS` | opcional, padrão `180` |

```bash
docker build -t quiz-bussola .
docker run --rm -p 8080:80 -e PAINEL_SENHA=escolha-uma-senha -v quiz_dados:/app/dados quiz-bussola
# http://localhost:8080 e http://localhost:8080/painel
```

Rodar uma cópia só (1 réplica). Hospedagem apenas de arquivos mostra o quiz, mas fica sem painel.

## O que está ligado (tudo em `site/index.html`)

| O quê | Valor |
| --- | --- |
| Checkout Hotmart | `Q107238351O` (constante `CHECKOUT`); leva junto UTMs, `src` e `sck` |
| Pixel da Meta | `776532458708522` |
| Vídeo de apresentação | embed `10061f32-585b-4484-8c4a-3d98fd233bca` |
| VSL | embed `a1a203c9-7f3e-4a64-84a0-f2c93ca176cf` |
| Pitch | 209,7 s, contados pela página (`PITCH`). Se o pitch for ligado no painel do player, usar 210 s; vale o que chegar primeiro |
| Busca de cidade | Open-Meteo, sem chave |

### Eventos

A lista está em `painel/etapas.json`: cada etapa do quiz, dos vídeos, da carta e da oferta tem um evento próprio, com o mesmo nome no pixel e no painel. Junto vão os padrões da Meta: `PageView`, `Lead` (recebeu a carta), `ViewContent` (viu a oferta) e `InitiateCheckout` (clicou para comprar). A compra (`Purchase`) vem da Hotmart.

- Com `META_TOKEN`, o servidor envia os mesmos eventos com o mesmo `event_id`, e a Meta junta os dois sem contar em dobro.
- As respostas, o nome e o nascimento não vão para a Meta nem para o painel. O painel guarda só a etapa, o assunto escolhido, o tipo de aparelho e as etiquetas do anúncio.
- `etapas.json` e `rastro.js` já estão embutidos em `site/index.html`. Mudou um nome, mude nos dois lugares.

## Testar

- `?teste=1` marca o aparelho como teste: ele sai do painel e do pixel. `?teste=0` desfaz.
- `?zerar=1` recomeça do início (o progresso fica guardado por 60 dias no aparelho).
- Se o aparelho derrubar o 3D, o quiz segue com as fotos de `site/astros/` e tenta religar o 3D sozinho (até 3 vezes).
- `?ver=video` abre direto na apresentação, só em `localhost` e na prévia.

Músicas: "Way Up", "Shaman", "My Regrets" e "Talisman", JMHBM (Free Music Archive), CC BY 4.0, editadas. O crédito aparece na página e precisa continuar lá.
