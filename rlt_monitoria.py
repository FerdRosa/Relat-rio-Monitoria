import streamlit as st
import pandas as pd
import plotly.express as px

# --- CONFIGURAÇÃO INICIAL ---
st.set_page_config(page_title="Dashboard de Qualidade", layout="wide")

# --- 1. FUNÇÕES UTILITÁRIAS ---
@st.cache_data
def carregar_dados(arquivo):
    """
    Carrega os dados a partir de um arquivo enviado pelo usuário.
    """
    try:
        # Lê o arquivo que foi passado como parâmetro
        df = pd.read_csv(arquivo, sep=',', encoding='utf-8', engine='python')
        df.columns = df.columns.str.strip()
        
        df['DATA DO TICKET'] = pd.to_datetime(df['DATA DO TICKET'], dayfirst=True, errors='coerce')
        df['NOTA'] = pd.to_numeric(df['NOTA'], errors='coerce')
        
        cols_txt = ['CANAL', 'CONCESSÃO', 'SUPERVISOR', 'Criado por', 'COLABORADOR', 'RODADA DE MONITORIA', 'CONSEQUÊNCIA']
        for col in cols_txt:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.title()
        return df
    except Exception as e:
        # Se der erro, retorna DataFrame vazio
        return pd.DataFrame()

def processar_motivos(df_col):
    lista = []
    for item in df_col.dropna():
        txt = str(item).replace('[', '').replace(']', '').replace('"', '').replace("'", "")
        lista.extend([m.strip().title() for m in txt.split(',') if m.strip()])
    
    if not lista: return pd.DataFrame(columns=['Motivo', 'Qtd'])
    return pd.Series(lista).value_counts().reset_index(name='Qtd').rename(columns={'index':'Motivo'})

def criar_opcoes(df, col):
    if col not in df: return ["TODOS"]
    return ["TODOS"] + sorted(list(df[col].dropna().unique()))

def filtrar_padrao(df, col, valor):
    if valor and "TODOS" not in valor: return df[df[col].isin(valor)]
    return df

def plot_barras_dinamicas(df, x, y, texto, titulo, cor_coluna=None, escala_cor=None, cor_fixa=None, altura_fixa=None, ordem='total ascending'):
    if cor_fixa:
        fig = px.bar(df, x=x, y=y, orientation='h', text=texto, title=titulo)
        fig.update_traces(marker_color=cor_fixa)
    else:
        fig = px.bar(df, x=x, y=y, orientation='h', text=texto, color=cor_coluna, title=titulo, color_continuous_scale=escala_cor)
    
    if altura_fixa:
        h = altura_fixa
    else:
        h = 250 + (len(df) * 35)
        
    fig.update_layout(yaxis={'categoryorder': ordem}, 
                      height=h,
                      margin=dict(l=20, r=20, t=40, b=20))
    return fig

def renderizar_filtros_padrao(df, key_suffix=""):
    st.sidebar.header("🔍 Filtros (Cascata)")
    
    d_min, d_max = df['DATA DO TICKET'].min(), df['DATA DO TICKET'].max()
    inter = st.sidebar.date_input("Período", value=(d_min, d_max), min_value=d_min, max_value=d_max, key=f"data_{key_suffix}")
    
    if len(inter) != 2: st.warning("Selecione data final."); st.stop()
    
    df_f = df[(df['DATA DO TICKET'].dt.date >= inter[0]) & (df['DATA DO TICKET'].dt.date <= inter[1])].copy()
    
    cols_filtro = {
        'CANAL': 'Canal', 
        'CONCESSÃO': 'Concessão', 
        'SUPERVISOR': 'Supervisor', 
        'Criado por': 'Monitor',
        'RODADA DE MONITORIA': 'Rodada'
    }
    
    for col_bd, label in cols_filtro.items():
        opcoes_disponiveis = criar_opcoes(df_f, col_bd)
        sel = st.sidebar.multiselect(label, opcoes_disponiveis, "TODOS", key=f"{col_bd}_{key_suffix}")
        df_f = filtrar_padrao(df_f, col_bd, sel)
        
    return df_f, inter

# ==============================================================================
# TELA DE UPLOAD (A PORTA DE ENTRADA)
# ==============================================================================
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/2921/2921222.png", width=50) # Ícone decorativo opcional
st.sidebar.title("📁 Importar Dados")

# Componente de Upload
arquivo_enviado = st.sidebar.file_uploader("Faça upload do arquivo 'Base Monitoria.csv'", type=["csv"])

# Lógica de Controle: Se não tiver arquivo, para tudo e mostra aviso.
if arquivo_enviado is None:
    st.title("📊 Dashboard de Qualidade")
    st.info("👈 **Para começar, arraste o arquivo CSV para a barra lateral esquerda.**")
    st.markdown("""
    ### Como usar:
    1. Exporte a planilha do Microsoft Lists em formato **.csv**.
    2. Arraste o arquivo para a área de upload na barra lateral.
    3. O Dashboard será gerado automaticamente.
    """)
    st.stop() # Interrompe o código aqui até o usuário enviar o arquivo

# Se o código chegou aqui, é porque tem arquivo!
df = carregar_dados(arquivo_enviado)

if df.empty:
    st.error("Não foi possível ler o arquivo. Verifique se é um CSV válido.")
    st.stop()

# --- DAQUI PARA BAIXO, O CÓDIGO É O MESMO (SÓ RODA SE TIVER DF) ---

st.sidebar.markdown("---") # Separador visual
st.sidebar.title("Navegação")
pag = st.sidebar.radio("Ir para:", ["📊 Relatório Supervisores", "👀 Visão Gerencial", "🔎 Busca Individual"])

# ==============================================================================
# PÁGINA 1: RELATÓRIO SUPERVISORES
# ==============================================================================
if pag == "📊 Relatório Supervisores":
    st.title("📊 Relatório Semanal de Qualidade")
    df_f, _ = renderizar_filtros_padrao(df, "sup")

    # KPIs
    st.subheader("Visão Geral")
    c1, c2 = st.columns([3, 1])
    with c1:
        k1, k2, k3, k4 = st.columns(4)
        zeros = len(df_f[df_f['CONSEQUÊNCIA'] == 'Zerou'])
        conf = ((len(df_f) - zeros) / len(df_f) * 100) if len(df_f) > 0 else 0
        k1.metric("Total", len(df_f)); k2.metric("Média", f"{df_f['NOTA'].mean():.2f}")
        k3.metric("Conformidade", f"{conf:.1f}%"); k4.metric("Zerados", zeros)
    with c2:
        df_c = df_f['CANAL'].value_counts().reset_index(name='Qtd')
        fig = px.pie(df_c, names='CANAL', values='Qtd', hole=0.4, color_discrete_sequence=px.colors.sequential.RdBu)
        fig.update_layout(margin=dict(t=0,b=0,l=0,r=0), height=120, showlegend=False)
        fig.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig, use_container_width=True)

    # Evolução
    st.markdown("---"); st.subheader("🔄 Média por Rodada")
    if 'RODADA DE MONITORIA' in df_f:
        if not df_f.empty:
            evo = df_f.groupby('RODADA DE MONITORIA')['NOTA'].mean().reset_index().sort_values('RODADA DE MONITORIA')
            fig_ev = px.line(evo, x='RODADA DE MONITORIA', y='NOTA', markers=True, text='NOTA')
            fig_ev.update_traces(textposition="top center", texttemplate='%{text:.1f}')
            fig_ev.update_yaxes(range=[0, 110])
            st.plotly_chart(fig_ev, use_container_width=True)
        else:
            st.info("Sem dados para exibir evolução.")

    # Ranking
    st.markdown("---"); st.subheader("🏆 Ranking Colaboradores")
    qtd = st.slider("Quantidade:", 3, 50, 10)
    base = df_f.groupby('COLABORADOR')['NOTA'].agg(['mean', 'count']).reset_index()
    base.columns = ['Colaborador', 'Média', 'Qtd']
    base['Média'] = base['Média'].round(2)
    
    rc1, rc2 = st.columns(2)
    with rc1:
        st.markdown("**🔵Top Melhores**")
        top = base.sort_values(['Média', 'Qtd'], ascending=[False, False]).head(qtd)
        st.plotly_chart(plot_barras_dinamicas(top, 'Média', 'Colaborador', 'Média', '', cor_coluna='Média', escala_cor='Blues'), use_container_width=True)
    with rc2:
        st.markdown("**🔴Outliers**")
        bot = base.sort_values(['Média', 'Qtd'], ascending=[True, False]).head(qtd)
        st.plotly_chart(plot_barras_dinamicas(bot, 'Média', 'Colaborador', 'Média', '', cor_coluna='Média', escala_cor='Reds_r', ordem='total descending'), use_container_width=True)

    # Motivos
    mc1, mc2, mc3 = st.columns(3)
    ALTURA_PADRAO = 450
    with mc1:
        st.subheader("📞 Motivo de Contato")
        tc = df_f['MOTIVO DE CONTATO'].value_counts().head(10).reset_index(name='Qtd')
        st.plotly_chart(plot_barras_dinamicas(tc, 'Qtd', 'MOTIVO DE CONTATO', 'Qtd', '', altura_fixa=ALTURA_PADRAO), use_container_width=True)
    with mc2:
        st.subheader("🚫 Zerou")
        if zeros > 0:
            tz = processar_motivos(df_f['MOTIVO ZEROU']).head(10)
            st.plotly_chart(plot_barras_dinamicas(tz, 'Qtd', 'Motivo', 'Qtd', '', cor_fixa='#FF4B4B', altura_fixa=ALTURA_PADRAO), use_container_width=True)
    with mc3:
        st.subheader("⚠️ Despontuou")
        td = processar_motivos(df_f['MOTIVO DESPONTUAÇÃO']).head(10)
        st.plotly_chart(plot_barras_dinamicas(td, 'Qtd', 'Motivo', 'Qtd', '', cor_fixa='#FFA500', altura_fixa=ALTURA_PADRAO), use_container_width=True)
        
    with st.expander("📂 Dados Completos"): st.dataframe(df_f)

# ==============================================================================
# PÁGINA 2: VISÃO GERENCIAL
# ==============================================================================
elif pag == "👀 Visão Gerencial":
    st.title("👀 Visão Gerencial")
    
    df_m, _ = renderizar_filtros_padrao(df, "ger")

    col1, col2 = st.columns([3, 1])
    with col1:
        c1, c2, c3 = st.columns(3)
        c1.metric("Monitorias", len(df_m)); c2.metric("Monitores", df_m['Criado por'].nunique())
        c3.metric("Média Geral", f"{df_m['NOTA'].mean():.2f}")
    with col2:
        df_c = df_m['CANAL'].value_counts().reset_index(name='Qtd')
        fig = px.pie(df_c, names='CANAL', values='Qtd', hole=0.4, color_discrete_sequence=px.colors.sequential.RdBu)
        fig.update_layout(margin=dict(t=0,b=0,l=0,r=0), height=120, showlegend=False)
        fig.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    ls1, ls2 = st.columns(2)
    with ls1:
        st.subheader("👥 Ranking Supervisores")
        sup = df_m.groupby('SUPERVISOR')['NOTA'].mean().reset_index().sort_values('NOTA')
        sup['NOTA'] = sup['NOTA'].round(2)
        st.plotly_chart(plot_barras_dinamicas(sup, 'NOTA', 'SUPERVISOR', 'NOTA', '', cor_coluna='NOTA', escala_cor='Blues'), use_container_width=True)
        
    with ls2:
        st.subheader("🚫 Zeros (Equipe)")
        z = df_m[df_m['CONSEQUÊNCIA']=='Zerou']['SUPERVISOR'].value_counts().reset_index(name='Qtd').sort_values('Qtd')
        if not z.empty: 
            st.plotly_chart(plot_barras_dinamicas(z, 'Qtd', 'SUPERVISOR', 'Qtd', '', cor_fixa='#FF4B4B'), use_container_width=True)
        else: st.info("Sem zeros no período.")

    lm1, lm2 = st.columns(2)
    with lm1:
        st.subheader("📊 Produtividade Monitor")
        prod = df_m['Criado por'].value_counts().reset_index(name='Qtd').sort_values('Qtd')
        st.plotly_chart(plot_barras_dinamicas(prod, 'Qtd', 'Criado por', 'Qtd', '', cor_coluna='Qtd', escala_cor='Viridis'), use_container_width=True)
    with lm2:
        st.subheader("⚖️ Calibração Monitor")
        cal = df_m.groupby('Criado por')['NOTA'].mean().reset_index().sort_values('NOTA')
        cal['NOTA'] = cal['NOTA'].round(2)
        st.plotly_chart(plot_barras_dinamicas(cal, 'NOTA', 'Criado por', 'NOTA', '', cor_coluna='NOTA', escala_cor='RdBu'), use_container_width=True)

# ==============================================================================
# PÁGINA 3: BUSCA INDIVIDUAL
# ==============================================================================
elif pag == "🔎 Busca Individual":
    st.title("🔎 Busca Individual")
    
    st.sidebar.header("Filtros")
    d_min, d_max = df['DATA DO TICKET'].min(), df['DATA DO TICKET'].max()
    inter = st.sidebar.date_input("Período", value=(d_min, d_max), min_value=d_min, max_value=d_max)
    if len(inter) != 2: st.warning("Selecione data final."); st.stop()
    
    df_periodo = df[(df['DATA DO TICKET'].dt.date >= inter[0]) & (df['DATA DO TICKET'].dt.date <= inter[1])]
    if df_periodo.empty: st.warning("Sem dados no período."); st.stop()

    l_sup = criar_opcoes(df_periodo, 'SUPERVISOR')
    sel_sup = st.sidebar.selectbox("Supervisor", l_sup)
    df_sel = filtrar_padrao(df_periodo, 'SUPERVISOR', [sel_sup]) if sel_sup != "TODOS" else df_periodo
    
    l_col = sorted(df_sel['COLABORADOR'].unique())
    if not l_col: st.warning("Nenhum colaborador encontrado."); st.stop()
    col_sel = st.sidebar.selectbox("Colaborador", l_col)
    
    df_u = df_periodo[df_periodo['COLABORADOR'] == col_sel].copy()
    
    st.subheader(f"👤 {col_sel}")
    st.caption(f"Filtro: {inter[0].strftime('%d/%m')} até {inter[1].strftime('%d/%m')}")
    
    hk1, hk2, hk3, hk4 = st.columns(4)
    hk1.metric("Supervisor", df_u['SUPERVISOR'].iloc[0])
    hk2.metric("Total", len(df_u)); hk3.metric("Média", f"{df_u['NOTA'].mean():.2f}")
    hk4.metric("Zeros", len(df_u[df_u['CONSEQUÊNCIA']=='Zerou']))
    st.markdown("---")

    gc1, gc2 = st.columns(2)
    with gc1:
        st.subheader("📈 Nota por Rodada")
        if 'RODADA DE MONITORIA' in df_u:
            evo = df_u.groupby('RODADA DE MONITORIA')['NOTA'].mean().reset_index().sort_values('RODADA DE MONITORIA')
            fig = px.line(evo, x='RODADA DE MONITORIA', y='NOTA', markers=True, text='NOTA')
            fig.update_traces(textposition="top center", texttemplate='%{text:.1f}')
            fig.update_yaxes(range=[0, 110])
            st.plotly_chart(fig, use_container_width=True)
            
    with gc2:
        st.subheader("📊 Classificação por Rodada")
        def classificar_erro(txt):
            txt = str(txt).upper()
            if 'ZEROU' in txt: return 'Zerou'
            if 'PADRÃO' in txt or 'PADRAO' in txt: return 'Padrão'
            return 'Despontuou'

        df_u['Tipo'] = df_u['CONSEQUÊNCIA'].apply(classificar_erro)
        agg = df_u.groupby(['RODADA DE MONITORIA', 'Tipo']).size().reset_index(name='Qtd')
        
        if not agg.empty:
            fig = px.bar(agg, x='RODADA DE MONITORIA', y='Qtd', color='Tipo',
                         title="Volume de Monitorias por Resultado",
                         color_discrete_map={'Zerou': '#FF4B4B', 'Despontuou': '#FFA500', 'Padrão': '#28a745'})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sem dados de classificação.")

    st.markdown("---")
    st.subheader("📋 Histórico de Monitorias")
    cols = ['DATA DO TICKET', 'RODADA DE MONITORIA', 'NOTA', 'CONSEQUÊNCIA', 'Criado por', 'OBSERVAÇÕES:']
    st.dataframe(df_u[cols].sort_values('DATA DO TICKET', ascending=False), hide_index=True, use_container_width=True)