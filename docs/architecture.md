# Arquitetura Técnica do Agente Editorial Científico

A arquitetura segue o padrão de **Pipeline de Dados estruturado**:

## 1. Módulo Extrator (`extractor.py`)
Responsável por descompactar o arquivo `.docx` (que é um ZIP de XMLs) e realizar o parsing do `word/document.xml` e `word/comments.xml`. 
- Utiliza a biblioteca `lxml` com XPath para encontrar tags de alterações rastreadas (`<w:ins>`, `<w:del>`) e referências de comentários (`<w:commentReference>`).
- Mapeia esses elementos de volta ao texto original em uma estrutura de dados de segmentos: `{'type': 'text/insertion/deletion/comment_ref', 'text': '...', 'author': '...'}`.

## 2. Agente Científico (`agent.py`)
Atua como o orquestrador do Modelo de Linguagem de Grande Escala (LLM).
- **Formatador de Prompt:** Transforma os segmentos XML em um formato legível para o LLM (ex: `[INSERTED: text]`, `[COMMENT id: text]`).
- **Configuração do LLM:** Utiliza o **Ollama em modo GPU** com um `system_prompt` rigoroso que impõe as diretrizes do PDD (Zero Alucinação, Rigor Científico, Rastreabilidade).
- **Saída Estruturada:** Solicita ao modelo uma resposta em JSON com os campos: `final_manuscript`, `responses_to_reviewers` (lista de objetos) e `editorial_notes` (lista de strings).

## 3. Gerador de Artefatos (`generator.py`)
Recebe os dados processados e reconstrói documentos `.docx` individuais.
- `Final Manuscript`: Gera um novo documento Word limpo, sem metadados de revisão, apenas com o texto final otimizado.
- `Response to Reviewers`: Cria uma tabela formatada vinculando cada comentário à sua resposta e ação executada.
- `Editorial Notes`: Gera uma lista de tópicos com as observações críticas que exigem atenção humana.

## 4. CLI Principal (`main.py`)
Ponto de entrada que gerencia argumentos de linha de comando, variáveis de ambiente (API Key) e orquestra o fluxo entre o Extrator, Agente e Gerador, além de realizar o tratamento básico de erros.

## Fluxo de Dados
```text
[Arquivo Word] -> Extrator (XML) -> Segmentos de Texto -> [LLM Prompt + Regras PDD] -> JSON -> Gerador -> [3 Arquivos Word de Saída]
```
