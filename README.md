# 4°Revisor — Agente Editorial Científico Automatizado

**Versão 0.01** | 100% local, gratuito e privado — powered by Ollama GPU

---

O **4°Revisor** é um agente de IA que processa manuscritos acadêmicos no formato `.docx` e gera três artefatos editoriais prontos para uso, sem enviar nenhum dado para a internet.

Ele age como um quarto revisor independente: lê os comentários dos revisores, analisa o texto e devolve sugestões cirúrgicas de melhoria — parágrafo por parágrafo.

---

## O que ele faz

A partir de um único arquivo Word (com comentários e/ou alterações rastreadas), o agente produz automaticamente:

| Artefato | Descrição |
|---|---|
| `Suggested_Changes.docx` | Alterações cirúrgicas: cada parágrafo que precisa mudar, com o texto **original** (fundo vermelho) e o texto **revisado** (fundo verde), mais o motivo da mudança |
| `Response_to_Reviewers.docx` | Tabela formal com resposta do autor a cada comentário de revisor + ação tomada |
| `Editorial_Notes.docx` | Notas estruturais e editoriais que exigem atenção do autor |

---

## Fluxo de trabalho

```
Seu .docx (com comentários dos revisores)
         │
         ▼
   [Extractor]  — lê parágrafos, comentários e alterações rastreadas
         │
         ▼
   [Agent]  — 3 chamadas LLM focadas (Ollama local)
     ├── Call 1: Respostas formais aos comentários dos revisores
     ├── Call 2: Notas editoriais estruturais
     └── Call 3: Alterações cirúrgicas por parágrafo (processado em chunks)
         │
         ▼
   [Generator]  — monta os 3 documentos Word de saída
         │
         ▼
   output/YYYYMMDD_HHMMSS/
     ├── Suggested_Changes.docx
     ├── Response_to_Reviewers.docx
     └── Editorial_Notes.docx
```

---

## Requisitos

- Python 3.10+
- [Ollama](https://ollama.com) instalado e rodando com suporte a GPU (NVIDIA ou AMD)
- Modelo baixado: `llama3` (ou outro de sua escolha)

---

## Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/Dias0202/Word_agent.git
cd Word_agent

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Baixe o modelo Ollama (apenas na primeira vez)
ollama pull llama3
```

---

## Uso

```bash
python src/main.py "seu_manuscrito.docx" --model llama3 --output_dir output
```

Os arquivos gerados ficam em `output/YYYYMMDD_HHMMSS/` — cada execução cria uma pasta nova para nunca sobrescrever resultados anteriores.

### Opções

| Argumento | Padrão | Descrição |
|---|---|---|
| `input_file` | — | Caminho para o `.docx` de entrada |
| `--model` | `llama3` | Nome do modelo Ollama a usar |
| `--output_dir` | `output` | Pasta raiz para os artefatos gerados |

---

## Estrutura do projeto

```
Word_agent/
├── src/
│   ├── main.py        # CLI — ponto de entrada
│   ├── extractor.py   # Parser OOXML: extrai parágrafos, comentários e tracked changes
│   ├── agent.py       # Orquestrador LLM com OllamaProvider
│   └── generator.py   # Gerador dos 3 documentos Word de saída
├── docs/
│   ├── README.md      # Documentação técnica detalhada
│   └── architecture.md
├── tests/
├── requirements.txt
└── README.md
```

---

## Princípios

1. **Zero alucinação** — o modelo só comenta o que está no documento; nunca inventa dados
2. **Rigor científico** — inglês acadêmico formal, foco em clareza e precisão
3. **Privacidade total** — seu manuscrito nunca sai da sua máquina
4. **Alterações cirúrgicas** — apenas os parágrafos que realmente precisam mudar são reescritos

---

## Modelos suportados

Qualquer modelo disponível no Ollama. Testado com:

| Modelo | Tamanho | Observação |
|---|---|---|
| `llama3` | 4.7 GB | Recomendado — bom equilíbrio qualidade/velocidade |
| `qwen2.5-coder:7b` | 4.7 GB | Alternativa para textos técnicos |

---

## Licença

[MIT](LICENSE) — uso livre, inclusive comercial.

---

*4°Revisor v0.01 — desenvolvido com Ollama + python-docx + lxml*
