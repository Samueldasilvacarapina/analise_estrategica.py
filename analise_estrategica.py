import streamlit as st
import google.generativeai as genai
import time
import os

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Estrategista Jurídico Update 1.0(Universal)", layout="wide", page_icon="🧠")

# --- ESTILO VISUAL ---
st.markdown("""
<style>
    .stAlert {font-weight: bold;}
    .reportview-container .main .block-container{max-width: 1000px;}
</style>
""", unsafe_allow_html=True)

# --- FUNÇÕES ---
def enviar_arquivo_gemini(uploaded_file):
    """Salva o PDF temporariamente e envia para o Google ler"""
    try:
        with open("temp_analise.pdf", "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        # Faz o upload para a nuvem do Google
        arquivo_enviado = genai.upload_file("temp_analise.pdf", mime_type="application/pdf")
        return arquivo_enviado
    except Exception as e:
        st.error(f"Erro no upload do arquivo: {e}")
        return None

# --- BARRA LATERAL (ONDE A MÁGICA ACONTECE) ---
with st.sidebar:
    st.header("🕵️ Configuração")
    
    # 1. PEGA A CHAVE (Do cofre ou digitada)
    if "GOOGLE_API_KEY" in st.secrets:
        api_key = st.secrets["GOOGLE_API_KEY"]
        st.success("✅ Chave segura carregada!")
    else:
        api_key = st.text_input("Cole sua API Key:", type="password")
    
    # 2. LISTA DE MODELOS (VERSÃO ANTI-ERRO)
    # Aqui o código lista tudo que sua conta tem acesso e deixa você escolher
    modelo_escolhido = ""
    if api_key:
        try:
            genai.configure(api_key=api_key)
            
            # Pede pro Google a lista de modelos disponíveis para VOCÊ
            modelos = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
            
            # Tenta deixar o 'flash' selecionado por padrão (é o mais rápido)
            index_padrao = 0
            for i, m in enumerate(modelos):
                if "flash" in m: index_padrao = i
            
            st.success(f"🤖 Conectado! {len(modelos)} modelos disponíveis.")
            
            # --- AQUI ESTÁ A SOLUÇÃO DO SEU PROBLEMA ---
            # Cria a caixa de seleção. Se o 1.5 não funcionar, você muda para o 2.0 aqui!
            modelo_escolhido = st.selectbox("Escolha o Cérebro da IA:", modelos, index=index_padrao)
            
        except Exception as e:
            st.error(f"Erro ao conectar com a chave: {e}")

# --- TELA PRINCIPAL ---
st.title("🧠 Estrategista Jurídico Update 1.0 (Análise de Processo)")
st.markdown("""
**Como funciona:** A IA lê o PDF inteiro (incluindo imagens/prints), encontra os pontos fracos e diz quais provas você precisa produzir para ganhar. Lembre-se ele esta em fase de testes então leia antes.
""")

arquivo_pdf = st.file_uploader("📂 Solte o PDF do Processo aqui", type=["pdf"])

if arquivo_pdf:
    st.info("Arquivo carregado. Clique no botão abaixo para iniciar a consultoria.")

# --- BOTÃO DE AÇÃO ---
if st.button("🔍 Analisar Estratégia do Caso", type="primary"):
    # Verifica se tem tudo o que precisa
    if not api_key:
        st.error("Falta a API Key (veja a barra lateral).")
    elif not modelo_escolhido:
        st.error("Aguarde o carregamento dos modelos na barra lateral.")
    elif not arquivo_pdf:
        st.warning("Envie um PDF primeiro.")
    else:
        status = st.empty()
        status.info("⏳ Enviando processo para leitura (Visão Computacional)...")
        
        try:
            # 1. Envia arquivo
            arquivo_nuvem = enviar_arquivo_gemini(arquivo_pdf)
            
            # 2. Configura a IA com o MODELO QUE VOCÊ ESCOLHEU
            status.info(f"🧠 Analisando estratégia usando: {modelo_escolhido}...")
            modelo = genai.GenerativeModel(modelo_escolhido)
            
            # 3. O Prompt (O Comando para o Advogado Sênior)
            prompt_analise = """
            ATUE COMO UM ESTRATEGISTA PROCESSUAL SÊNIOR.
            
            TAREFA:
            Leia o arquivo PDF anexo (processo judicial) e forneça um relatório tático para vencer a causa.
            
            ESTRUTURA DA RESPOSTA:
            
            ### 1. RESUMO DOS FATOS
            O que aconteceu? (Resumo curto).
            
            ### 2. ANÁLISE DE RISCO
            - **Pontos Fortes:** O que já temos de bom?
            - **Pontos Fracos/Buracos:** O que falta provar? Onde podemos perder?
            
            ### 3. CHECKLIST DE PROVAS (A PARTE MAIS IMPORTANTE)
            Liste exatamente o que o advogado deve pedir ao cliente HOJE.
            (Ex: "Pedir extratos bancários de 2023", "Pedir testemunha que viu X", "Tirar foto do local Y").
            *Foque em provas para cobrir os pontos fracos.*
            
            ### 4. PRÓXIMO PASSO PROCESSUAL
            Qual a melhor peça ou atitude a tomar agora?
            """
            
            # 4. Geração (com proteção contra travamento)
            try:
                resposta = modelo.generate_content([prompt_analise, arquivo_nuvem])
            except Exception as e:
                if "429" in str(e): # Se o Google pedir para esperar
                    status.warning("⏳ Muita informação... esperando 10 segundos...")
                    time.sleep(10)
                    resposta = modelo.generate_content([prompt_analise, arquivo_nuvem])
                else:
                    raise e
            
            # 5. Mostra o Resultado
            status.success("Análise Estratégica Pronta!")
            st.markdown("---")
            st.markdown(resposta.text)
            
            # 6. Limpeza (apaga o arquivo temporário do PC)
            if os.path.exists("temp_analise.pdf"):
                os.remove("temp_analise.pdf")

        except Exception as e:
            st.error(f"Ocorreu um erro: {e}")