# Evidências do FintechGuard

Este diretório reúne os artefatos entregáveis de análise, segurança, arquitetura e treinamento. Relatórios e imagens ficam junto ao grupo de evidência correspondente.

## EDA e classificação

- [Relatório de EDA](eda/EDA_REPORT.md) — problema, dados, análise, insights e próximos passos para o TP3.
- [Notebook executável](eda/eda_tp2.ipynb) — heatmap Seaborn e teste Mann–Whitney com SciPy.
- [Gráficos exportados](eda/graficos/) e [métricas/auditorias do dataset](eda/) — saídas reproduzíveis da análise e treinamento.
- [Evidências do classificador](01_classificador/) — imagens e registro do treinamento V2; o modelo ativo na API é V3. Para recalcular as métricas do V3 sem retreinar, execute `python3 scripts/evaluate_intent_classifier.py`. O script gera `01_classificador/metricas_v3.json` com ROC-AUC OVR, métricas e interpretação por classe. Os datasets de validação atualmente são sintéticos.

### Interpretação da avaliação V3

Na validação disponível (996 mensagens, todas marcadas como `synthetic`), o V3 obteve accuracy, F1 macro e ROC-AUC OVR macro de 1,00. A precisão, recall, F1 e ROC-AUC OVR por classe também foram 1,00, sem falsos positivos ou falsos negativos nas cinco classes. A matriz de confusão ficou diagonal: billing inquiry (200), cancellation request (200), product inquiry (199), refund request (199) e technical issue (198) foram classificados corretamente.

Esse resultado descreve somente a validação sintética usada; não é evidência de desempenho em atendimento real e deve ser confrontado com amostras independentes rotuladas. O relatório JSON contém as métricas individuais e essa limitação.

Como verificação complementar, `python3 tests/evaluate_unseen_intents.py` avalia 20 mensagens escritas separadamente do treinamento. Na execução atual, accuracy foi 0,90 e F1 macro 0,89. A classe `refund request` teve recall 0,50 (2 de 4 exemplos foram classificados como `billing inquiry` e `cancellation request`); `billing inquiry` e `cancellation request` tiveram precision 0,80 por esses falsos positivos. `product inquiry` e `technical issue` tiveram F1 1,00 na pequena amostra. Esses exemplos independentes não são mensagens reais de atendimento e o tamanho reduzido não permite estimar desempenho em produção.

### Versionamento do classificador

O caminho usado pela inferência é `fintechguard_agents/intent_classifier_v3.joblib`, gerado por `fintechguard_agents/grid_search_intent_classifier.py`. `intent_classifier_v2.joblib` e `treinamento_v2.txt` são evidências históricas. `fintechguard_agents/train_intent_classifier.py` é legado e grava `intent_classifier.joblib`, sem sufixo; não é o modelo carregado atualmente pela API. Manter esse mapeamento junto às próximas versões para evitar divergência entre treinamento, documentação e implantação.

## Segurança e arquitetura

- [Relatório final da auditoria](seguranca/relatorio_auditoria_final.md) — controles, estado e plano de validação.
- [Relatório narrativo OWASP ZAP](seguranca/owasp_zap_report.md) — análise passiva e tratamento dos alertas previamente documentados.
- [Capturas do ZAP](seguranca/img/) — imagens de apoio.
- [Diagrama de fluxo de dados](arquitetura/DiagramaDeFluxoDeDados.png).

- [Escopo dos testes automatizados](testes.md).
- [Evidências separadas do TP5](tp5/README.md) — memória persistente, ferramenta Pydantic e controle do uso de ferramentas.

## Limite das evidências do ZAP

O arquivo CSV recebido em 9 de novembro de 2026 é um histórico de tráfego HTTP do proxy; não contém a exportação de alertas com IDs, descrições e severidades. Portanto, os relatórios narrativos não substituem o export HTML/JSON do ZAP. Esse artefato permanece pendente para fechar a rastreabilidade dos findings.
