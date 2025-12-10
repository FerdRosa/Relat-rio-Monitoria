import streamlit as st
import pandas as pd
import plotly.express as px

# --- CONFIGURAÇÃO INICIAL ---
st.set_page_config(page_title="Dashboard de Qualidade", layout="wide")

# --- PALETA DE CORES DA EMPRESA ---
COR_PRINCIPAL = '#0028a5'    # Azul Escuro (Sidebar e Títulos)
COR_SECUNDARIA = '#1574b8'   # Azul Médio (Fundo KPIs)
COR_DESTAQUE = '#31ccc7'     # Ciano (Detalhes e números)
COR_ERRO = '#FF4B4B'
COR_ALERTA = '#FFA500'
COR_SUCESSO = '#28a745'

# Escala Corporativa para os gráficos
ESCALA_CORPORATIVA = ['#DCE3E9', '#31ccc7', '#1574b8', '#0029b7', '#0028a5']

# --- CSS: APENAS O NECESSÁRIO PARA BRANDING ---
def aplicar_estilo_personalizado():
    st.markdown(f"""
        <style>
        /* 1. BARRA LATERAL (Sidebar) - Mantemos Azul da Empresa */
        [data-testid="stSidebar"] {{
            background-color: {COR_PRINCIPAL};
        }}
        /* Texto da Sidebar forçado para BRANCO (pois o fundo é escuro) */
        [data-testid="stSidebar"] * {{
            color: white !important;
        }}
        
        /* 2. FILTROS (Ajuste visual para combinar) */
        /* Botões e Sliders */
        div.stButton > button, div.stSlider > div > div > div > div {{
            background-color: {COR_DESTAQUE} !important;
            color: {COR_PRINCIPAL} !important;
        }}
        /* Tags selecionadas */
        span[data-baseweb="tag"] {{
            background-color: {COR_DESTAQUE} !important;
            color: black !important;
        }}
        
        /* 3. CARTÕES DE KPI (Destaque visual) */
        div[data-testid="metric-container"] {{
            background-color: {COR_SECUNDARIA}; /* Fundo Azul Médio */
            border-radius: 10px;
            padding: 15px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border: 1px solid rgba(255,255,255,0.1);
        }}
        /* Rótulo do KPI (Branco) */
        div[data-testid="metric-container"] label {{
            color: white !important;
        }}
        /* Valor do KPI (Ciano para destaque) */
        div[data-testid="metric-container"] div[data-testid="stMetricValue"] {{
            color: {COR_DESTAQUE} !important;
        }}
        
        /* 4. AJUSTES GERAIS */
        #MainMenu {{visibility: hidden;}}
        footer {{visibility: hidden;}}
        </style>
    """, unsafe_allow_html=True)

aplicar_estilo_personalizado()

# --- 1. FUNÇÕES UTILITÁRIAS ---
@st.cache_data
def carregar_dados(arquivo):
    try:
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

# --- FUNÇÃO DE GRÁFICO (ADAPTADA PARA FUNDO PADRÃO) ---
def plot_barras_dinamicas(df, x, y, texto, titulo, cor_coluna=None, escala_cor=None, cor_fixa=None, altura_fixa=None, ordem='total ascending'):
    tem_titulo = titulo != ""
    titulo_grafico = titulo if tem_titulo else None
    
    if cor_fixa:
        fig = px.bar(df, x=x, y=y, orientation='h', text=texto, title=titulo_grafico)
        fig.update_traces(marker_color=cor_fixa)
        fig.update_layout(showlegend=False)
    else:
        escala = escala_cor if escala_cor else ESCALA_CORPORATIVA
        fig = px.bar(df, x=x, y=y, orientation='h', text=texto, color=cor_coluna, title=titulo_grafico, color_continuous_scale=escala)
        if not cor_coluna:
            fig.update_traces(marker_color=COR_PRINCIPAL) # Azul principal se for cor única
    
    if altura_fixa:
        h = altura_fixa
    else:
        h = 250 + (len(df) * 35)
        
    margem_topo = 30 if tem_titulo else 0

    fig.update_layout(
        yaxis={'categoryorder': ordem}, 
        height=h,
        margin=dict(l=20, r=20, t=margem_topo, b=20),
        paper_bgcolor='rgba(0,0,0,0)', # Transparente para se adaptar ao Light/Dark mode
        plot_bgcolor='rgba(0,0,0,0)', 
        # REMOVIDO font={'color': 'white'} para o Plotly decidir automático (Preto no Light / Branco no Dark)
        title_font_color=COR_PRINCIPAL, # Títulos sempre no Azul da empresa
        xaxis_title=None,
        yaxis_title=None
    )
    # Grade suave
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    fig.update_yaxes(title_text='')
    return fig

def renderizar_filtros_padrao(df, key_suffix=""):
    st.sidebar.header("🔍 Filtros")
    d_min, d_max = df['DATA DO TICKET'].min(), df['DATA DO TICKET'].max()
    inter = st.sidebar.date_input("Período", value=(d_min, d_max), min_value=d_min, max_value=d_max, key=f"data_{key_suffix}")
    if len(inter) != 2: st.warning("Selecione data final."); st.stop()
    
    df_f = df[(df['DATA DO TICKET'].dt.date >= inter[0]) & (df['DATA DO TICKET'].dt.date <= inter[1])].copy()
    cols_filtro = {'CANAL': 'Canal', 'CONCESSÃO': 'Concessão', 'SUPERVISOR': 'Supervisor', 'Criado por': 'Monitor', 'RODADA DE MONITORIA': 'Rodada'}
    for col_bd, label in cols_filtro.items():
        opcoes_disponiveis = criar_opcoes(df_f, col_bd)
        sel = st.sidebar.multiselect(label, opcoes_disponiveis, "TODOS", key=f"{col_bd}_{key_suffix}")
        df_f = filtrar_padrao(df_f, col_bd, sel)
    return df_f, inter

def renderizar_secao_motivos(df_dados):
    st.markdown("---")
    st.subheader("📊 Análise de Motivos e Ofensores")
    mc1, mc2, mc3 = st.columns(3)
    ALTURA_PADRAO = 450
    
    with mc1:
        st.caption("📞 Principais Motivos de Contato")
        tc = df_dados['MOTIVO DE CONTATO'].value_counts().head(10).reset_index(name='Qtd')
        # Azul Principal
        st.plotly_chart(plot_barras_dinamicas(tc, 'Qtd', 'MOTIVO DE CONTATO', 'Qtd', '', cor_fixa=COR_PRINCIPAL, altura_fixa=ALTURA_PADRAO), use_container_width=True)
    
    with mc2:
        st.caption("🚫 Principais Motivos: ZEROU")
        if not df_dados.empty:
            tz = processar_motivos(df_dados['MOTIVO ZEROU']).head(10)
            if not tz.empty:
                st.plotly_chart(plot_barras_dinamicas(tz, 'Qtd', 'Motivo', 'Qtd', '', cor_fixa=COR_ERRO, altura_fixa=ALTURA_PADRAO), use_container_width=True)
            else: st.info("Sem motivos de 'Zero'.")
    
    with mc3:
        st.caption("⚠️ Principais Motivos: DESPONTUOU")
        if not df_dados.empty:
            td = processar_motivos(df_dados['MOTIVO DESPONTUAÇÃO']).head(10)
            if not td.empty:
                st.plotly_chart(plot_barras_dinamicas(td, 'Qtd', 'Motivo', 'Qtd', '', cor_fixa=COR_ALERTA, altura_fixa=ALTURA_PADRAO), use_container_width=True)
            else: st.info("Sem motivos de 'Despontuação'.")

# ==============================================================================
# TELA DE UPLOAD
# ==============================================================================
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/2921/2921222.png", width=50)
st.sidebar.title("📁 Importar Dados")
arquivo_enviado = st.sidebar.file_uploader("Faça upload do arquivo CSV", type=["csv"])

if arquivo_enviado is None:
    st.title("📊 Dashboard de Qualidade")
    st.info("👈 **Arraste seu arquivo CSV na barra lateral para começar.**")
    st.stop()

df = carregar_dados(arquivo_enviado)
if df.empty: st.error("Erro ao ler arquivo."); st.stop()

st.sidebar.markdown("---")
st.sidebar.title("Navegação")
pag = st.sidebar.radio("Ir para:", ["📊 Relatório Supervisores", "👀 Visão Gerencial", "🔎 Busca Individual"])

# ==============================================================================
# PÁGINA 1
# ==============================================================================
if pag == "📊 Relatório Supervisores":
    st.title("📊 Relatório Semanal de Qualidade")
    df_f, _ = renderizar_filtros_padrao(df, "sup")

    st.subheader("Visão Geral")
    c1, c2 = st.columns([3, 1])
    with c1:
        k1, k2, k3, k4 = st.columns(4)
        total = len(df_f)
        zeros = len(df_f[df_f['CONSEQUÊNCIA'] == 'Zerou'])
        perc_zeros = (zeros / total * 100) if total > 0 else 0
        conf = ((total - zeros) / total * 100) if total > 0 else 0
        k1.metric("Total", total); k2.metric("Média", f"{df_f['NOTA'].mean():.2f}")
        k3.metric("Assertividade", f"{conf:.1f}%"); k4.metric("Zerados", f"{zeros} ({perc_zeros:.1f}%)")
    with c2:
        df_c = df_f['CANAL'].value_counts().reset_index(name='Qtd')
        fig = px.pie(df_c, names='CANAL', values='Qtd', hole=0.4, color_discrete_sequence=ESCALA_CORPORATIVA)
        fig.update_layout(margin=dict(t=0,b=0,l=0,r=0), height=120, showlegend=False,
                          paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        fig.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---"); st.subheader("🔄 Média por Rodada")
    if 'RODADA DE MONITORIA' in df_f and not df_f.empty:
        evo = df_f.groupby('RODADA DE MONITORIA')['NOTA'].mean().reset_index().sort_values('RODADA DE MONITORIA')
        fig_ev = px.line(evo, x='RODADA DE MONITORIA', y='NOTA', markers=True, text='NOTA')
        fig_ev.update_traces(textposition="top center", texttemplate='%{text:.1f}', line_color=COR_PRINCIPAL)
        fig_ev.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        fig_ev.update_yaxes(range=[0, 110], showgrid=True, gridcolor='rgba(128,128,128,0.2)'); fig_ev.update_xaxes(showgrid=False)
        st.plotly_chart(fig_ev, use_container_width=True)

    st.markdown("---"); st.subheader("🏆 Ranking Colaboradores")
    qtd = st.slider("Qtd:", 3, 50, 10)
    base = df_f.groupby('COLABORADOR')['NOTA'].agg(['mean', 'count']).reset_index()
    base.columns = ['Colaborador', 'Média', 'Qtd']
    base['Média'] = base['Média'].round(2)
    rc1, rc2 = st.columns(2)
    with rc1:
        st.markdown("**🔵Top Melhores**")
        top = base.sort_values(['Média', 'Qtd'], ascending=[False, False]).head(qtd)
        st.plotly_chart(plot_barras_dinamicas(top, 'Média', 'Colaborador', 'Média', '', cor_coluna='Média', escala_cor=ESCALA_CORPORATIVA), use_container_width=True)
    with rc2:
        st.markdown("**🔴Outliers**")
        bot = base.sort_values(['Média', 'Qtd'], ascending=[True, False]).head(qtd)
        st.plotly_chart(plot_barras_dinamicas(bot, 'Média', 'Colaborador', 'Média', '', cor_coluna='Média', escala_cor='Reds_r', ordem='total descending'), use_container_width=True)

    renderizar_secao_motivos(df_f)
    with st.expander("📂 Dados Completos"): st.dataframe(df_f)

# ==============================================================================
# PÁGINA 2
# ==============================================================================
elif pag == "👀 Visão Gerencial":
    st.title("👀 Visão Gerencial")
    df_m, _ = renderizar_filtros_padrao(df, "ger")
    col1, col2 = st.columns([3, 1])
    with col1:
        c1, c2, c3, c4 = st.columns(4)
        total = len(df_m); zeros = len(df_m[df_m['CONSEQUÊNCIA'] == 'Zerou'])
        perc_zeros = (zeros / total * 100) if total > 0 else 0
        c1.metric("Monitorias", total); c2.metric("Monitores", df_m['Criado por'].nunique())
        c3.metric("Média Geral", f"{df_m['NOTA'].mean():.2f}"); c4.metric("Zerados", f"{zeros} ({perc_zeros:.1f}%)")
    with col2:
        df_c = df_m['CANAL'].value_counts().reset_index(name='Qtd')
        fig = px.pie(df_c, names='CANAL', values='Qtd', hole=0.4, color_discrete_sequence=ESCALA_CORPORATIVA)
        fig.update_layout(margin=dict(t=0,b=0,l=0,r=0), height=120, showlegend=False,
                          paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        fig.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig, use_container_width=True)
    st.markdown("---")
    ls1, ls2 = st.columns(2)
    with ls1:
        st.subheader("👥 Ranking Supervisores")
        sup = df_m.groupby('SUPERVISOR')['NOTA'].mean().reset_index().sort_values('NOTA')
        sup['NOTA'] = sup['NOTA'].round(2)
        st.plotly_chart(plot_barras_dinamicas(sup, 'NOTA', 'SUPERVISOR', 'NOTA', '', cor_coluna='NOTA', escala_cor=ESCALA_CORPORATIVA), use_container_width=True)
    with ls2:
        st.subheader("🚫 Zeros (Equipe)")
        z = df_m[df_m['CONSEQUÊNCIA']=='Zerou']['SUPERVISOR'].value_counts().reset_index(name='Qtd').sort_values('Qtd')
        if not z.empty: st.plotly_chart(plot_barras_dinamicas(z, 'Qtd', 'SUPERVISOR', 'Qtd', '', cor_fixa=COR_ERRO), use_container_width=True)
        else: st.info("Sem zeros.")
    lm1, lm2 = st.columns(2)
    with lm1:
        st.subheader("📊 Produtividade Monitor")
        prod = df_m['Criado por'].value_counts().reset_index(name='Qtd').sort_values('Qtd')
        st.plotly_chart(plot_barras_dinamicas(prod, 'Qtd', 'Criado por', 'Qtd', '', cor_coluna='Qtd', escala_cor=ESCALA_CORPORATIVA), use_container_width=True)
    with lm2:
        st.subheader("⚖️ Calibração Monitor")
        cal = df_m.groupby('Criado por')['NOTA'].mean().reset_index().sort_values('NOTA')
        cal['NOTA'] = cal['NOTA'].round(2)
        st.plotly_chart(plot_barras_dinamicas(cal, 'NOTA', 'Criado por', 'NOTA', '', cor_coluna='NOTA', escala_cor='RdBu'), use_container_width=True)
    renderizar_secao_motivos(df_m)

# ==============================================================================
# PÁGINA 3
# ==============================================================================
elif pag == "🔎 Busca Individual":
    st.title("🔎 Busca Individual")
    st.sidebar.header("Filtros")
    d_min, d_max = df['DATA DO TICKET'].min(), df['DATA DO TICKET'].max()
    inter = st.sidebar.date_input("Período", value=(d_min, d_max), min_value=d_min, max_value=d_max)
    if len(inter) != 2: st.warning("Selecione data final."); st.stop()
    df_periodo = df[(df['DATA DO TICKET'].dt.date >= inter[0]) & (df['DATA DO TICKET'].dt.date <= inter[1])]
    if df_periodo.empty: st.warning("Sem dados."); st.stop()
    l_sup = criar_opcoes(df_periodo, 'SUPERVISOR')
    sel_sup = st.sidebar.selectbox("Supervisor", l_sup)
    df_sel = filtrar_padrao(df_periodo, 'SUPERVISOR', [sel_sup]) if sel_sup != "TODOS" else df_periodo
    l_col = sorted(df_sel['COLABORADOR'].unique())
    if not l_col: st.warning("Nenhum colaborador."); st.stop()
    col_sel = st.sidebar.selectbox("Colaborador", l_col)
    df_u = df_periodo[df_periodo['COLABORADOR'] == col_sel].copy()
    st.subheader(f"👤 {col_sel}")
    st.caption(f"Filtro: {inter[0].strftime('%d/%m')} até {inter[1].strftime('%d/%m')}")
    hk1, hk2, hk3, hk4 = st.columns(4)
    total_u = len(df_u); zeros_u = len(df_u[df_u['CONSEQUÊNCIA']=='Zerou'])
    perc_zeros_u = (zeros_u / total_u * 100) if total_u > 0 else 0
    hk1.metric("Supervisor", df_u['SUPERVISOR'].iloc[0]); hk2.metric("Total", total_u)
    hk3.metric("Média", f"{df_u['NOTA'].mean():.2f}"); hk4.metric("Zerados", f"{zeros_u} ({perc_zeros_u:.1f}%)")
    st.markdown("---")
    gc1, gc2 = st.columns(2)
    with gc1:
        st.subheader("📈 Nota por Rodada")
        if 'RODADA DE MONITORIA' in df_u:
            evo = df_u.groupby('RODADA DE MONITORIA')['NOTA'].mean().reset_index().sort_values('RODADA DE MONITORIA')
            fig = px.line(evo, x='RODADA DE MONITORIA', y='NOTA', markers=True, text='NOTA')
            fig.update_traces(textposition="top center", texttemplate='%{text:.1f}', line_color=COR_PRINCIPAL)
            fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            fig.update_yaxes(range=[0, 110], showgrid=True, gridcolor='rgba(128,128,128,0.2)'); fig.update_xaxes(showgrid=False)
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
            fig = px.bar(agg, x='RODADA DE MONITORIA', y='Qtd', color='Tipo', title="Volume por Resultado",
                         color_discrete_map={'Zerou': COR_ERRO, 'Despontuou': COR_ALERTA, 'Padrão': COR_SUCESSO})
            fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("Sem dados de classificação.")
    st.markdown("---"); st.subheader("📋 Histórico")
    cols = ['DATA DO TICKET', 'RODADA DE MONITORIA', 'NOTA', 'CONSEQUÊNCIA', 'Criado por', 'OBSERVAÇÕES:']
    st.dataframe(df_u[cols].sort_values('DATA DO TICKET', ascending=False), hide_index=True, use_container_width=True)
