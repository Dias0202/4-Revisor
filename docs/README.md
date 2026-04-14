# Agente Editorial Científico Avançado (Edição Gratuita e Open Source - Ollama GPU)

Este sistema é um Agente Editorial Científico automatizado projetado para processar manuscritos acadêmicos no formato Microsoft Word (.docx) **sem custos de API**, utilizando o **Ollama em modo GPU** para máximo desempenho.

## 🚀 Processamento 100% Local, Gratuito e em GPU
O sistema utiliza o **Ollama**, permitindo que você execute modelos poderosos como `Llama 3`, `Mistral` ou `Phi-3` diretamente na sua placa de vídeo (GPU), garantindo privacidade total, alta velocidade e custo zero.

## Funcionalidades principais
*   **Processamento de Word (.docx):** Extração de texto, comentários e alterações rastreadas.
*   **Ollama GPU:** Integração nativa com Ollama para processamento local acelerado.
*   **Geração de Artefatos:**
    *   `Final_Manuscript.docx`: Versão limpa e otimizada.
    *   `Response_to_Reviewers.docx`: Tabela de respostas aos revisores.
    *   `Editorial_Notes.docx`: Notas técnicas e alertas.

## 🛠 Requisitos e Instalação

1.  **Instalar o Ollama (Com suporte a GPU):**
    *   Baixe em: [ollama.com](https://ollama.com)
    *   Certifique-se de que seus drivers de GPU (NVIDIA/AMD) estão atualizados.
    *   Após instalar, baixe o modelo desejado: `ollama run llama3`

2.  **Instalar Dependências Python:**
    ```bash
    pip install python-docx lxml ollama
    ```

## 📖 Como usar (Ollama GPU)

Certifique-se de que o Ollama está rodando e execute:

```bash
python src/main.py seu_manuscrito.docx --model llama3
```

## 🏗 Estrutura do Projeto
*   `src/agent.py`: Implementação do Agente Científico e OllamaProvider.
*   `src/extractor.py`: Parser XML para documentos Word.
*   `src/generator.py`: Criador de documentos de saída.
*   `src/main.py`: CLI de orquestração (Hardcoded para Ollama).

## ⚖️ Licença e Princípios
O sistema segue rigorosamente:
1.  **Zero Alucinação:** Se o modelo não tiver dados, ele dirá "Insufficient information".
2.  **Rigor Científico:** Foco em inglês acadêmico de alto nível.
3.  **Privacidade:** Seus dados nunca saem da sua máquina.
