# Basics Requirements
import pathlib
import os
from dash import Dash, callback, html, dcc, dash_table, Input, Output, State, MATCH, ALL

# Dash Bootstrap Components
import dash_bootstrap_components as dbc

# Data
import json
from datetime import datetime as dt
# Data
import math
import numpy as np
import datetime as dt
import pandas as pd
import json

#### cod alex
import pandas as pd
import numpy as np
import json
import re
import unicodedata

# LOAD THE DIFFERENT FILES
from functions.csv_importer import fuente_dic, referencias, caracteristicas, caracteristicas_invertido#, elementos, elementos_cvlac, elementos_scopus
#from functions.csv_importer import gruplac_articulos, gruplac_basico, gruplac_caplibros, gruplac_integrantes,gruplac_libros, gruplac_oarticulos, gruplac_olibros, gruplac_cdoctorado, gruplac_cmaestria, gruplac_disenoind,gruplac_empresatec,gruplac_innovaempresa,gruplac_instituciones,gruplac_lineas,gruplac_otecnologicos,gruplac_pdoctorado,gruplac_plantapiloto,gruplac_pmaestria,gruplac_prototipos,gruplac_software,scopus_autores,scopus_productos,cvlac_articulos,cvlac_basico,cvlac_caplibros,cvlac_libros,cvlac_empresatec,cvlac_innovaempresa,cvlac_lineas,cvlac_tecnologicos,cvlac_prototipos,cvlac_software,cvlac_areas,cvlac_reconocimiento,cvlac_identificadores


####################################################################################
# Add the dash_Img
####################################################################################

#################################################################################
#Inicialización de parametros necesarios para filtros de explorador del dashboard
#################################################################################

#Opciones de fuentes a mostrar...
opciones_fuente=list(fuente_dic.keys())

DATE_FEATURES = {
    'Fecha',
    'Fecha de Registro',
    'Fecha de Formación',
    'Fecha de Publicación',
}
MULTI_VALUE_COLUMNS = {
    'areas',
    'tema',
    'palabras',
    'palabras_clave_autor',
    'palabras_clave_index',
    'lineas',
    'institucion',
    'pais',
    'sectores',
    'programas',
    'nombre_grupo',
}


def normalizar_texto(value):
    text = str(value or '').strip().lower()
    text = unicodedata.normalize('NFKD', text)
    return ''.join(char for char in text if not unicodedata.combining(char))


def opciones_unicas(values, split_values=False):
    seen = set()
    result = []
    for value in values.dropna().astype(str):
        candidates = value.split(';') if split_values else [value]
        for candidate in candidates:
            candidate = candidate.strip()
            key = normalizar_texto(candidate)
            if not key or key in {'nan', 'none', 'no aplica'} or key in seen:
                continue
            seen.add(key)
            result.append(candidate)
    return sorted(result, key=normalizar_texto)


def filtrar_fuente(fuente, condicion):
    data=fuente_dic[fuente]
    #Opciones de elementos a mostrar...
    if condicion=='option':
        opc_elemento=list(data.keys())#El cambio de esta variable debe afectar directamente el filtro elemento
        return opc_elemento
    elif condicion=='data':
        data=pd.DataFrame()
        return data

def filtrar_elemento(elemento,fuente,condicion):
    data=fuente_dic[fuente][elemento].drop(['autores'], axis=1, errors='ignore').copy()
    if condicion=='option':
        data=data.drop(['activa','nacionalidad'], axis=1, errors='ignore')
        opc_caracteristica=pd.Series(data.columns).replace(caracteristicas).to_list()
        opc_caracteristica.append('Todos')
        return opc_caracteristica
    elif condicion=='data':
        return data

def filtrar_caracteristica(caracteristica,elemento,fuente):
    data=fuente_dic[fuente][elemento].drop(['autores'], axis=1, errors='ignore').copy()
    columna=caracteristicas_invertido.get(caracteristica)

    if caracteristica=='Todos':
        return None, []

    if columna is None or columna not in data.columns:
        return '', []

    #tags, en este caso la entrada es una lista de elementos
    if (caracteristica=='Nombre') and (elemento=='Institución'):
        return [], opciones_unicas(data[columna])

    if caracteristica in ['Tipo','Lugar','Revista','ISSN','Editorial','Disponibilidad',
                          'Mercado','Aval','Programas','Idioma','Agencia Fundadora','Revista de Publicación',
                          'Verificado','Certificación','Clasificación','Categoría','Sexo',
                          'Área']:
        return [], opciones_unicas(data[columna])

    if caracteristica in ['Áreas','Temáticas','Palabras Clave de Autor','Palabras Clave Indizadas',
                          'Nombre de la Línea','Institución','Palabras Clave','País',
                          'Nombre de Grupo']:
        return [], opciones_unicas(data[columna], split_values=True)

    #text, tipo string
    if caracteristica in ['Código de GrupLAC','Nombre','Nombre del Capítulo','Libro','Nombre del Curso',
                          'Nombre del Programa','Nombre Comercial','Título','Código de CVLAC','Plataforma',
                          'Ambiente','Sectores']:
        return '', []

    #date(years) o rango numérico
    if caracteristica in DATE_FEATURES or caracteristica == 'Citaciones':
        return (), []

    return '', []

def filtrar_entrada(entrada,caracteristica,elemento,fuente):
    data=fuente_dic[fuente][elemento].drop(['autores'], axis=1, errors='ignore').copy()
    columna=caracteristicas_invertido.get(caracteristica)

    if columna is None or columna not in data.columns:
        return data.iloc[0:0].copy()

    if isinstance(entrada, list):
        seleccionados = {normalizar_texto(value) for value in entrada if str(value).strip()}
        if not seleccionados:
            return data

        values = data[columna].fillna('').astype(str)
        if columna in MULTI_VALUE_COLUMNS:
            mask = values.map(
                lambda value: bool(
                    seleccionados
                    & {normalizar_texto(token) for token in value.split(';') if token.strip()}
                )
            )
        else:
            mask = values.map(lambda value: normalizar_texto(value) in seleccionados)
        return data[mask].copy()

    if isinstance(entrada, str):
        query = normalizar_texto(entrada)
        if not query:
            return data
        mask = data[columna].fillna('').astype(str).map(
            lambda value: query in normalizar_texto(value)
        )
        return data[mask].copy()

    if caracteristica == 'Citaciones':
        nums = pd.to_numeric(data[columna], errors='coerce')
        start, end = _parse_range(entrada)
        mask = nums.notna()
        if start is not None:
            mask &= nums >= start
        if end is not None:
            mask &= nums <= end
        return (
            data[mask]
            .assign(_orden=nums[mask])
            .sort_values(by='_orden', ascending=False)
            .drop(columns='_orden')
        )

    fechas = pd.to_datetime(data[columna], errors='coerce')
    years = fechas.dt.year
    start, end = _parse_range(entrada)
    mask = years.notna()
    if start is not None:
        mask &= years >= start
    if end is not None:
        mask &= years <= end
    return data[mask].sort_values(by=columna, ascending=False).copy()


def _parse_range(entrada):
    try:
        start, end = entrada
    except (TypeError, ValueError):
        return None, None

    def parse(value):
        if value is None or str(value).strip() == '':
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    start = parse(start)
    end = parse(end)
    if start is not None and end is not None and start > end:
        start, end = end, start
    return start, end



##############################################################################
# key Picker
##############################################################################
# palabras=pd.Series([x.strip() for item in df_articulos.palabras.str.split(',') for x in item if x.strip() != '']).value_counts()
# key_picker = dcc.Dropdown(id="key_dropdown", options=[{"label": palabra, "value": palabra} for palabra in palabras.index], multi=True)

# Define las opciones del Dropdown
option_source = dcc.Dropdown(
    id='filter_fuente',
    options = opciones_fuente,
    value = 'CVLAC',  # Valor inicial seleccionado
    clearable = False
)
option_element = dcc.Dropdown(
    id='filter_element',
    placeholder='Elija un tipo',
    options = [],
    value = None  # Valor inicial seleccionado
)
component_filters= html.Div(children=[html.H4("Elija una característica:",className="title_white",style={"color":"white"}),
        html.Div(
            dcc.Dropdown(
                id='filter_feature',
                options = [],
                disabled =True,
                value = None
            ),
        id='div_feature'),
        html.H4("Ingrese el valor de la característica:",className="title_white",style={"color":"white"}),
        html.Div(children=[
            dcc.Input(
                id='filter_inputs',
                placeholder='Inactivo',
                disabled =True,
                value = None
            )],
        id='div_input')],
id='component_filters')

#############################################################################
# Sidebar Layout
#############################################################################
sidebar_explorer = html.Div(
    [
        html.H2("Filtro para la exploración de los datos",style={"color":"white","text-align":"center"} ),   
        html.Hr(),  
        ####################################################
        # Layout static here
        ####################################################
        html.H4("Elija la fuente de los datos:",className="title_white",style={"color":"white"}),
        option_source,
        html.H4("Elija el tipo de producto:",className="title_white",style={"color":"white"}),
        option_element,
        ####################################################
        # Layout dynamic here
        ####################################################
        component_filters,
        html.Button('Filtrar', id='button_state', n_clicks=0, disabled=True),
        
    ],
    className="dash-sidebar",    
)
def dataset_explorer (dataset_base,elemento,fuente):
    #dataset_explorador=globals()[str(referencias[fuente][elemento])].iloc[list(dataset_base.index)]
    dataset_explorador=dataset_base
    return dataset_explorador