# FarmaVila · Farmácia virtual na AWS

Projeto educacional da DIO. A FarmaVila é uma farmácia fictícia de bairro. A proposta é permitir que um visitante consulte itens de higiene e simule a reserva de uma unidade antes de sair de casa.

A [vitrine](index.html) e a [API Python](app.py) compartilham o mesmo endereço. O [modelo AWS SAM](template.yaml) descreve a infraestrutura em CloudFormation. O projeto foi validado localmente e ainda não foi implantado na AWS.

## Arquitetura

```mermaid
flowchart LR
    A[Visitante] -->|HTTPS| B[API Gateway HTTP API]
    B --> C[Lambda Python]
    C -->|GetItem e UpdateItem| D[(DynamoDB)]
    C -. Logs de execução .-> E[CloudWatch Logs]
```

| Serviço | Aplicação | Decisão de custo |
| --- | --- | --- |
| API Gateway | Encaminha a página, o catálogo e as reservas | Uma HTTP API atende as três rotas. O modelo define limites de tráfego. |
| Lambda | Entrega o HTML e aplica as regras de estoque | A função usa 128 MB e tempo máximo de dez segundos. Dispensa manter uma máquina ligada para visitas esporádicas. |
| DynamoDB | Armazena o saldo por código de produto | Capacidade sob demanda evita dimensionar leituras e escritas para o pico. |

Cada visita ao catálogo faz três leituras, uma por produto. Esse custo cresce com o número de itens. Para uma loja maior, a evolução seria paginar o catálogo e servir os arquivos estáticos separadamente. Antes de implantar, estime requisições, duração da função, leituras, gravações, armazenamento e logs na [calculadora AWS](https://calculator.aws/). Não há economia medida neste protótipo.

## Como funciona

| Rota | Resultado |
| --- | --- |
| GET / | Vitrine com preços em reais e estoque |
| GET /produtos | Lista de sabonete, escova dental e algodão, com preços em centavos |
| POST /reservas/{sku} | Desconta uma unidade do produto escolhido |

Cada item começa com dez unidades virtuais. A primeira reserva cria o registro com nove. Quando dois visitantes disputam a última unidade, a condição da escrita exige que o estoque ainda seja positivo. Uma reserva esgotada retorna HTTP 409. Um código desconhecido retorna 404.

**Limites do laboratório** — O endpoint é público e cada clique aceito reduz o estoque. Não há identificação de clientes, expiração, pagamento, receitas, pedidos reais ou venda de medicamentos. Para produção, seriam necessários controle de acesso, deduplicação de pedidos e um processo de confirmação ou cancelamento. Não insira dados reais.

## Verificar localmente

Em um ambiente Python 3.13 com as ferramentas de desenvolvimento instaladas, execute na raiz:

```bash
python -m pip install boto3 cfn-lint
python -m unittest -v
cfn-lint template.yaml
```

Os [cinco testes](test_app.py) simulam o DynamoDB e cobrem a página, o catálogo, a reserva, o esgotamento e um produto inválido. Não exigem credenciais. Abrir o HTML isoladamente não conecta a API.

## Implantação opcional

A implantação pode gerar cobrança. Use uma conta de laboratório com AWS CLI configurada e AWS SAM CLI instalada. Trabalhe em uma cópia limpa do projeto, pois a pasta atual é empacotada para a função.

```bash
sam build
sam deploy --guided --stack-name farmavila-demo
```

Revise a região, a função IAM e a exposição pública antes de confirmar. A função recebe acesso de leitura e atualização apenas à tabela criada pela pilha. Consulte a saída **Endpoint** e abra o endereço no navegador.

### Teste de aceitação na nuvem

1. Em uma pilha nova, confira os três produtos com dez unidades.
2. Reserve um sabonete e recarregue a página. O saldo esperado é nove.
3. Esgote o produto. O botão deve ficar desativado. Um novo POST para /reservas/sabonete deve retornar 409.
4. Confirme que os outros produtos continuam com dez unidades.

Ao terminar o laboratório, use `sam delete --stack-name farmavila-demo` na mesma região para remover a pilha e seus dados de teste. Confira recursos remanescentes, inclusive logs, no console da AWS.