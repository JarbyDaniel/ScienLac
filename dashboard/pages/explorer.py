from datetime import date
import ast

from dash import dcc
from dash import html, Input, Output, callback, clientside_callback, dash_table, State
import pandas as pd
from functions.csv_importer import referencias, caracteristicas


# LOAD THE DIFFERENT FILES
from lib.filter_explorer import sidebar_explorer,filtrar_fuente,filtrar_entrada, filtrar_elemento,filtrar_caracteristica
from functions.csv_importer import gruplac_articulos, gruplac_basico, gruplac_caplibros, gruplac_integrantes,gruplac_libros, gruplac_oarticulos, gruplac_olibros, gruplac_cdoctorado, gruplac_cmaestria, gruplac_disenoind,gruplac_empresatec,gruplac_innovaempresa,gruplac_instituciones,gruplac_lineas,gruplac_otecnologicos,gruplac_pdoctorado,gruplac_plantapiloto,gruplac_pmaestria,gruplac_prototipos,gruplac_software,scopus_autores,scopus_productos,cvlac_articulos,cvlac_basico,cvlac_caplibros,cvlac_libros,cvlac_empresatec,cvlac_innovaempresa,cvlac_lineas,cvlac_tecnologicos,cvlac_prototipos,cvlac_software,cvlac_areas,cvlac_reconocimiento,cvlac_identificadores


table_explorer = dcc.Loading(
    [
        html.Div(
            [
                dash_table.DataTable(
                    id='table_date',
                    data=[],
                    columns=None,
                    page_size=50,
                    page_action='native',
                    sort_action='native',
                    export_format='csv',
                    export_headers='display',
                    cell_selectable=False,
                    style_as_list_view=True,
                    fixed_rows={'headers': True},
                    style_table={
                        'overflowX': 'auto',
                        'maxHeight': '68vh',
                        'minWidth': '100%',
                    },
                    style_header={
                        'position': 'sticky',
                        'top': 0,
                        'backgroundColor': '#f8fafc',
                        'color': '#475569',
                        'fontWeight': '600',
                        'fontSize': '11px',
                        'textTransform': 'uppercase',
                        'border': '0',
                        'borderBottom': '1px solid #e2e8f0',
                    },
                    style_cell={
                        'padding': '10px 12px',
                        'border': '0',
                        'borderBottom': '1px solid #eef2f7',
                        'fontFamily': 'inherit',
                        'fontSize': '12px',
                        'textAlign': 'left',
                        'minWidth': '100px',
                        'maxWidth': '320px',
                        'overflow': 'hidden',
                        'textOverflow': 'ellipsis',
                        'whiteSpace': 'normal',
                    },
                    style_data_conditional=[
                        {'if': {'row_index': 'odd'}, 'backgroundColor': '#fbfdff'},
                    ],
                ),
            ],
            id='explorer-table-wrap',
            style={'display': 'none'},
        ),
    ],
    type='circle',
)

layout = html.Div([
    sidebar_explorer,
    html.Div([
        html.Div([
            html.Div([
                html.H2("Explorador de datos"),
                html.P("Consulte, ordene y filtre los registros con el buscador general."),
            ]),
            html.Span("0 registros", id='result-count', className='explorer-count'),
        ], className='explorer-header'),
        html.Div(
            dcc.Input(
                id='table_search',
                type='search',
                placeholder='Buscar en toda la tabla',
                className='explorer-search-input',
                disabled=True,
            ),
            className='explorer-search',
        ),
        html.Div([
            html.H3("Seleccione un tipo de producto", id='explorer-empty-title'),
            html.P(
                "Elija la fuente y el tipo de producto para empezar a explorar los datos.",
                id='explorer-empty-message',
            ),
        ], id='explorer-empty', className='explorer-empty'),
        table_explorer,
        dcc.Store(id='table-store'),
    ], className='explorer-panel'),
], className='dash-body explorer-layout', style={"color": "black"})


@callback(
    [Output('filter_element', 'options'), Output('filter_element','value')],
    Input('filter_fuente', 'value')
)
def actualizar_fuente_seleccionada(fuente):
    opciones_elemento = filtrar_fuente(fuente, 'option')    
    return opciones_elemento, None

@callback(
    Output('component_filters', 'children'),
    [Input('filter_element', 'value'), Input('filter_fuente', 'value')]
)
def actualizar_elemento_seleccionado(elemento, fuente): 
    if elemento == None:
        div_component= [html.H4("Elija una característica a filtrar:",className="title_white",style={"color":"white"}),
        html.Div(
            dcc.Dropdown(
                id='filter_feature',
                options = [],
                disabled =True,
                value = None,
                placeholder='Tipo Requerido'
            ),
        id='div_feature'),
        html.H4("Ingrese el valor de la característica:",className="title_white",style={"color":"white"}),
        html.Div(children=[
            dcc.Input(
                id='filter_inputs',
                placeholder='Característica Requerida',
                type='text',
                disabled =True,
                value = None,
            )],
            id='div_input')]
    else:
        opciones_caracteristica=filtrar_elemento(elemento, fuente,'option')
        div_component = [html.H4("Elija una característica a filtrar:",className="title_white",style={"color":"white"}),
        html.Div(
            dcc.Dropdown(
                id='filter_feature',
                placeholder='Elija una característica',
                options = opciones_caracteristica,
                value = None,             
            ),
        id='div_feature'),
        html.H4("Ingrese el valor de la característica:",className="title_white",style={"color":"white"}),
        html.Div(children=[
            dcc.Input(
                id='filter_inputs',
                placeholder='Característica Requerida',
                type='text',
                disabled =True,
                value = None
            )],
        id='div_input')]  
    return div_component
@callback(
    Output('div_input', 'children'),
    [Input('filter_feature', 'value'),Input('filter_element', 'value'), Input('filter_fuente', 'value')]
)
def actualizar_caractersitica_seleccionada(caracteristica,elemento,fuente):  
    
    if (elemento == None) or (caracteristica == None):
        valor_entrada = None
    else:
        try:
            valor_entrada, opciones_entrada=filtrar_caracteristica(caracteristica,elemento,fuente)
        except KeyError:
            valor_entrada = None
    if type(valor_entrada) == str:
        filter =  dcc.Input(id='filter_inputs', placeholder='Ingrese el valor', type='text', value='')
    elif type(valor_entrada) == list:
        filter = dcc.Dropdown(id="filter_inputs", placeholder='Elija el valor', options= opciones_entrada, multi=True, optionHeight=47)#,maxHeight=100)
    elif type(valor_entrada) == tuple:
        if caracteristica == 'Citaciones':
            #year_today = date.today().year
            #option_drop = list(range(scopus_productos['citado'].astype('int64').min(),scopus_productos['citado'].astype('int64').max()))
            #print('drop: ',option_drop)   
            #filter = dbc.Input(id="date_start", type="number", min=1975, max=year_today, step=1, placeholder='Año inicial'), dcc.Input(id="date_end", type="number", min=0, max=year_today, step=1 , disabled = True, placeholder='Año final'), dcc.Input(id='filter_inputs', style={'display': 'none'})
            filter = dcc.Input(id="date_start", placeholder='Número Mínimo de Citas', value=None), dcc.Input(id="date_end",disabled = True, placeholder='Número Máximo de Citas', value= None), dcc.Input(id='filter_inputs', style={'display': 'none'})
            
        else:
            #year_today = date.today().year
            option_drop = list(range(1975,date.today().year+1))
            #print('drop: ',option_drop)   
            #filter = dbc.Input(id="date_start", type="number", min=1975, max=year_today, step=1, placeholder='Año inicial'), dcc.Input(id="date_end", type="number", min=0, max=year_today, step=1 , disabled = True, placeholder='Año final'), dcc.Input(id='filter_inputs', style={'display': 'none'})
            filter = dcc.Dropdown(id="date_start", placeholder='Año inicial', options = option_drop, value=None), dcc.Dropdown(id="date_end", options= [],disabled = True, placeholder='Año final', value= None), dcc.Input(id='filter_inputs', style={'display': 'none'})
    elif (valor_entrada is None) and (caracteristica == 'Todos'):
        filter = dcc.Input(id='filter_inputs', placeholder='Todos', value='', disabled=True)
    else:
        filter = dcc.Input(id='filter_inputs', placeholder='Característica Requerida', value='', disabled=True)
    return filter

@callback(
     [Output('date_end', 'options'),Output('date_end','disabled'),Output('date_end','value')],
     [Input('date_start', 'value'),State('filter_feature', 'value')]
 )
def validate_date_end(minimo,caracteristica):  
    if ((minimo == None) or (minimo == '')) and (caracteristica != 'Citaciones'):
        return [1975,date.today().year], True, None
    try:
        if caracteristica == 'Citaciones' :
            return None, False, None
        else:
            return list(range(int(minimo),date.today().year+1)), False, None
    except Exception as e:
        return None, True, None
        

@callback(
    Output('filter_inputs', 'value'),
    State('date_start', 'value'),
    Input('date_end','value'),
    State('filter_feature', 'value')
 )
def filter_inputs_contructor(inicial, final, caracteristica):
    #print('i:',inicial,' f:',final)
    if caracteristica!='Citaciones':
        if (final == None) and ((inicial == None) or (inicial == '')):
            fechas = str((1975, date.today().year))
        elif (final == None) and ((inicial != None) and (inicial != '')):
            fechas = str((inicial, date.today().year))
        else:
            fechas = str((inicial, final))
    else:
        fechas = str((inicial, final))
    return fechas

@callback(
    Output('button_state', 'disabled'),
    Output('table_search', 'disabled'),
    Input('filter_element', 'value'),
)
def toggle_filter_button(elemento):
    return elemento is None, elemento is None


@callback(Output('table_search', 'value'), Input('filter_element', 'value'), prevent_initial_call=True)
def clear_search(elemento):
    return ''


def _empty_result(title, message):
    return (
        [],
        None,
        '0 registros',
        {'display': 'flex'},
        {'display': 'none'},
        title,
        message,
    )


@callback(
    [
        Output('table_date', 'data'),
        Output('table_date', 'columns'),
        Output('result-count', 'children'),
        Output('explorer-empty', 'style'),
        Output('explorer-table-wrap', 'style'),
        Output('explorer-empty-title', 'children'),
        Output('explorer-empty-message', 'children'),
    ],
    [Input('button_state', 'n_clicks')],
    [
        State('filter_fuente', 'value'),
        State('filter_element', 'value'),
        State('filter_feature', 'value'),
        State('filter_inputs', 'value'),
    ],
    prevent_initial_call=True,
)
def display(boton, fuente, elemento, caracteristica, entrada):
    if not elemento:
        return _empty_result(
            'Seleccione un tipo de producto',
            'Elija la fuente y el tipo de producto para empezar a explorar los datos.',
        )

    if isinstance(entrada, str) and entrada.strip().startswith('('):
        try:
            entrada_temp = ast.literal_eval(entrada)
            if isinstance(entrada_temp, tuple):
                entrada = entrada_temp
        except (ValueError, SyntaxError):
            pass

    try:
        if caracteristica and entrada not in (None, ''):
            data = filtrar_entrada(entrada, caracteristica, elemento, fuente)
        else:
            data = filtrar_elemento(elemento, fuente, 'data')
    except Exception as exc:
        print('explorer filter error:', exc)
        return _empty_result(
            'No se pudo aplicar el filtro',
            'Revise el valor ingresado e intente nuevamente.',
        )

    if data.shape[0] < 1:
        return _empty_result(
            'Sin coincidencias',
            'No se encontraron registros con los filtros aplicados. '
            'Pruebe con otro valor o seleccione "Todos".',
        )

    tabla = globals().get(str(referencias[fuente][elemento]))
    if tabla is None:
        return _empty_result(
            'No fue posible mostrar los datos',
            'No fue posible recuperar la tabla de datos seleccionada.',
        )

    data = tabla.loc[data.index].copy().fillna('No Aplica').astype(str)

    if fuente == 'SCOPUS':
        data = data.drop(
            ['scopus_id', 'eid', 'issue', 'numero_articulo', 'pag_inicio',
             'pag_fin', 'pag_count', 'affil_id', 'abstract',
             'etapa_publicacion', 'autores_id'],
            axis=1,
            errors='ignore',
        )
        mask = data['institucion'].str.len() > 300
        data.loc[mask, 'institucion'] = data.loc[mask, 'institucion'].str.slice(stop=300) + '...'
        mask = data['autores'].str.len() > 300
        data.loc[mask, 'autores'] = data.loc[mask, 'autores'].str.slice(stop=200) + '...'
        mask = data['pais'].str.len() > 300
        data.loc[mask, 'pais'] = data.loc[mask, 'pais'].str.slice(stop=300) + '...'
        data = data.rename(columns={'nombre_publicacion': 'revista'})
    else:
        data = data.drop(['volumen', 'fasciculo', 'paginas'], axis=1, errors='ignore')

    columns = [
        {'name': caracteristicas.get(column, column), 'id': column}
        for column in data.columns
    ]
    count = f'{data.shape[0]:,}'.replace(',', '.')
    return (
        data.to_dict('records'),
        columns,
        f'{count} registros',
        {'display': 'none'},
        {'display': 'block'},
        '',
        '',
    )



clientside_callback(
    """
    function(data) {
        if (window.__explorerSkipCache) {
            window.__explorerSkipCache = false;
            return window.dash_clientside.no_update;
        }
        window.__explorerFullData = data;
        return data;
    }
    """,
    Output('table-store', 'data'),
    Input('table_date', 'data'),
)

clientside_callback(
    """
    function(search, data, elemento) {
        const no_update = window.dash_clientside.no_update;
        if (!elemento || data === null || data === undefined) {
            return [no_update, no_update, no_update, no_update, no_update, no_update];
        }
        const normalize = function (value) {
            return (value === null || value === undefined ? '' : String(value))
                .normalize('NFD')
                .replace(/[\\u0300-\\u036f]/g, '')
                .toLowerCase();
        };
        const query = normalize(search);
        const rows = query
            ? data.filter(function (row) {
                return Object.values(row).some(function (value) {
                    return normalize(value).includes(query);
                });
            })
            : data;
        window.__explorerSkipCache = true;
        const count = rows.length.toLocaleString('es-CO') + ' registros';
        return [
            rows,
            count,
            rows.length ? {display: 'none'} : {display: 'flex'},
            rows.length ? {display: 'block'} : {display: 'none'},
            rows.length ? '' : 'Sin coincidencias',
            rows.length ? '' : 'No se encontraron registros con esa búsqueda.'
        ];
    }
    """,
    Output('table_date', 'data', allow_duplicate=True),
    Output('result-count', 'children', allow_duplicate=True),
    Output('explorer-empty', 'style', allow_duplicate=True),
    Output('explorer-table-wrap', 'style', allow_duplicate=True),
    Output('explorer-empty-title', 'children', allow_duplicate=True),
    Output('explorer-empty-message', 'children', allow_duplicate=True),
    Input('table_search', 'value'),
    State('table-store', 'data'),
    State('filter_element', 'value'),
    prevent_initial_call=True,
)
