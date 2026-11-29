from dash import  html

#layout to serve the about_us path where is the information about our team
layout = html.Div([        
        html.Div([
            html.A([html.H1("Alexander Mosquera Perdomo"),html.Img(src='assets/img/alex.jpg',className='card-image'),
            html.P("Estudiante de Ingeniería Electrónica y Telecomunicaciones, analista de datos y entusiasta del emprendimiento en desarrollo sostenible. Curioso, responsable, comprometido y apasionado por el aprendizaje y la innovación. Con experiencia en el desarrollo de proyectos académicos y de investigación apoyados en el flujo de datos, en áreas de inteligencia artificial y gestión del conocimiento.", style={'height':'16rem'})], 
            className='card card-body',href='https://www.linkedin.com/in/alexander-mosquera-perdomo-a08364231/')
        ], className='col-1'),
        html.Div([
            html.A([html.H1("Jarby Daniel Salazar Galindez"),html.Img(src='assets/img/hugo_r.jpg',className='card-image'),
            html.P("Estudiante de Ingeniería Electrónica y Telecomunicaciones, analista de datos y entusiasta del emprendimiento en desarrollo sostenible. Curioso, responsable, comprometido y apasionado por el aprendizaje y la innovación. Con experiencia en el desarrollo de proyectos académicos y de investigación apoyados en el flujo de datos, en áreas de inteligencia artificial y gestión del conocimiento.", style={'height':'16rem'})], 
            className='card card-body',href='https://www.linkedin.com/in/alexander-mosquera-perdomo-a08364231/')
        ], className='col-1'),
], className='row top')