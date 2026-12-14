from flask import render_template, request
from app import app, forms
import pandas_module as pd_mod
import registry_module as reg_mod
from datetime import timedelta, datetime, date
import json
import pathlib

#register the route into the object "routing table" (URL -> function) 
@app.route('/')
@app.route('/index')
def index():
    user = {'username': 'Octav'}
    #invokes jinja
    return render_template('index.html', title = 'Home', user=user)

@app.route('/index/<name>')
def index_name(name):
    user= {'username': name}
    return render_template('index.html', title='Home', user=user)

@app.route('/login')
def login():
    form = forms.LoginForm()
    #render.template automatically search for templates in templates folder
    return render_template('login.html', title='Sign In', form=form)

@app.route('/registru')
#any fetch of data will return a list of dictionaries
def registru():
    connection = reg_mod.get_connection()
    with connection.cursor() as cursor:
        stmt = "select nrinreg, dtinreg FROM registru"
        cursor.execute(stmt)
        records = cursor.fetchall()
    return render_template('registru.html', title='Registru', records=records, modify=False)

@app.route('/filter')
def filter_home():
    return render_template('filtru.html')

@app.route('/apply_filter', methods=['POST']) #what about methods
def apply():
    filter_in = request.form.get('inputs') is not None
    filter_out = request.form.get('outputs') is not None
    filter_all = request.form.get('all') is not None

    connection = reg_mod.get_connection()

    if filter_in is True:
        emitent = request.form.get('issuer')
        nr_inreg_emitent = request.form.get('nr_issuer')
        descriere = request.form.get('input_des')
        catre = request.form.get('to')
        raspuns = request.form.get('answer')

        with connection.cursor() as cursor:
            stmt = """SELECT nrinreg, dtinreg
               WHERE emitent = %s AND nrinreg = %s AND continut_int = %d AND repartizat = %d AND continut_ies = %d"""
            cursor.execute(stmt,(emitent,nr_inreg_emitent,descriere,catre,raspuns))
            #to continue with return numbers and dates in registru template
    
    return render_template('filtru.html')

@app.route('/iesire')
def iesire():
    return render_template('iesire.html')

@app.route('/intrare')
def intrare():
    return render_template('intrare.html')

@app.route('/reg-details')
def reg_details():
    return render_template('partials/details-panel.html')

#methods declare what type of request the route can handle
@app.route('/card-details', methods=['POST'])
def card_details():
    #request.form = dictionary style containing payload of request.
    #we use get() to not crash if a key does not exist.
    #to implement sql query for the actual document
    card_nr = request.form.get('card_nr')
    card_date = request.form.get('card_date')
    connection = reg_mod.get_connection()
    with connection.cursor() as cursor:
        stmt = """SELECT iddoc, nrinreg, dtinreg, subnrinreg, subdtinreg, inties, modintrare, tipintrare, termen_zile, termen_data, emitent, emailemitent, nrinregemit, dtinregemit, destinatar, emaildestinatar, compartiment_ies, continut_int,
            continut_ies, repartdanu,repartizat, dtrepar, tipiesire, modexp, solras_danu, solras_data, nrinregdest, dtinregdest, nrinreg_cnx, dtinreg_cnx, inddos, mot_anul, stare, utilizator, last_update FROM registru WHERE nrinreg=%s"""
        cursor.execute(stmt,(card_nr))
        record = cursor.fetchone()
        termen_zile = record.get('termen_zile')
        #str->datetime->str so i can add days ( strptime = string parse time )
        #the text indicates the value of each part of the string
        termen_data =  (datetime.strptime(card_date, '%Y-%m-%d') + timedelta(days=termen_zile)).strftime('%Y-%m-%d')
    return render_template('partials/card-details.html', document_number=card_nr, document_date=card_date,
        input_mode=record.get('modintrare'),type_mode=record.get('tipintrare'), issuer=record.get('emitent'),
        nr_issuer=record.get('nrinregemit'), period_days=record.get('termen_zile',0), allocated=record.get('repartdanu'),
        description_in=record.get('continut_int'), solutioned=record.get('solras_danu'), solutionated_date = termen_data,
        description_out=record.get('continut_ies'), dest_nr=record.get('nrinregdest'), out_mode=record.get('tip_iesire'),
        modify=False)

@app.route('/apply-filter')
def details_home():
    return render_template('partials/details-panel.html')

@app.route('/filter/in')
def filter_in():
    return render_template('partials/filtru-in.html')

@app.route('/filter/in/response', methods=['POST'])
def filter_in_outcome():
    emitent = request.form.get('issuer',None)
    nr_emitent = request.form.get('nr_issuer', None)
    cont_int = request.form.get('input_des', None)
    cont_ies = request.form.get('answer', None)
    int_start = request.form.get('date_from', None)
    int_end = request.form.get('date_to', None)

    connection = reg_mod.get_connection()
    with connection.cursor() as cursor:
        stmt = """SELECT iddoc, nrinreg, dtinreg FROM registru WHERE """

        filters = {}
        
        if emitent != "":
            stmt += " emitent = %s AND"
            filters['emitent'] = emitent
        if nr_emitent != "":
            stmt += " nrinregemit = %s AND"
            filters['nr_emitent'] = nr_emitent
        if cont_int != "":
            stmt += " continut_int = %s AND"
            filters['cont_int'] = cont_int
        if cont_ies != "":
            stmt += " continut_ies = %s AND"
            filters['cont_ies'] = cont_ies
        if int_start and int_end != "":
            stmt += " dtinreg BETWEEN %s AND %s"
            filters['int_start'] = int_start
            filters['int_end'] = int_end
        elif int_start != "":
            stmt += " dtinreg >= %s"
            filters['int_start'] = int_start
        elif int_end != "":
            stmt += " dtinreg <= %s"
            filters['int_end'] = int_end

        #[:-3 to remove last AND]
        if stmt[-3:] == 'AND':
            stmt = stmt[:-3]

        print(filters.values())

        cursor.execute(stmt,list(filters.values()))
        records = cursor.fetchall()

    with open ('json_filter_in.json','w') as outfile:
        json.dump(filters, outfile, indent=2) 

    filtered_response = render_template('partials/filtered-cards.html', in_=True, records=records)
    comeback = render_template('partials/details-panel.html', modify=False)
    return f'''
            {filtered_response}
            <div hx-swap-oob="innerHTML:.details-panel">
                {comeback}
            </div>'''

@app.route('/filter/out')
def filter_out():
    return render_template('partials/filtru-out.html')

@app.route('/filter/out/response', methods=['POST'])
def filter_out_outcome():
    emitent = request.form.get('emitent', None)
    nr_emitent = request.form.get('nr_issuer', None)
    rep_to = request.form.get('to', None)
    cont_int = request.form.get('input-des', None)
    cont_ies = request.form.get('answer', None)
    int_start = request.form.get('date_from', None)
    int_end = request.form.get('date_to', None)

    connection = reg_mod.get_connection()
    with connection.cursor() as cursor:
        stmt = """SELECT iddoc, nrinreg, dtinreg FROM registru"""
        conditions = []
        filters = {}

        if emitent != "":
            conditions.append(" emitent = %s AND")
            filters['emitent'] = emitent
        if nr_emitent != "":
            conditions.append("nrinregemit = %s AND")
            filters['nr_emitent'] = nr_emitent
        if rep_to != "":
            conditions.append("repartizat = %s AND")
            filters['rep_to'] = rep_to
        if cont_int != "":
            conditions.append(" continut_int = %s AND")
            filters['cont_int'] = cont_int
        if cont_ies != "":
            conditions.append(" continut_ies = %s AND")
            filters['cont_ies'] = cont_ies

        if int_start and int_end != "":
            conditions.append(" dtinreg BETWEEN %s AND %s")
            filters['int_start'] = int_start
            filters['int_end'] = int_end
        elif int_start != "":
            conditions.append(" dtinreg >= %s")
            filters['int_start'] = int_start
        elif int_end != "":
            conditions.append(" dtinreg <= %s")
            filters['int_end'] = int_end

        cursor.execute(stmt,list(filters.values()))
        records = cursor.fetchall()

    with open ('json_filter_out.json','w') as outfile:
        json.dump(filters, outfile, indent=2)

    filtered_response = render_template('partials/filtered-cards.html', out_=True, records=records)
    comeback = render_template('partials/details-panel.html', modify=False)
    #does jinja render here or in html?
    return f''' 
            {filtered_response}
            <div hx-swap-oob="innerHTML:.details-panel">
                {comeback}
            </div>'''

@app.route('/filter_settings_in')
def filterin_upload():
    filters = []
    try:
        with open('json_filter_in.json', 'r') as json_settings:
            filters = json.load(json_settings)
    #FileNotFound: file missing; DecodeError: syntax - blank
    except(FileNotFoundError, json.JSONDecodeError):
        return render_template('partials/filtru-in.html')
    return render_template('partials/filtru-in.html', emitent=filters.get('emitent'), nr=filters.get('nr_emitent'),cont=filters.get('cont_int'),
        rasp=filters.get('cont_ies'), start=filters.get('int_start'), end=filters.get('int_end'))

@app.route('/filter_settings_out')
def filterout_upload():
    filters = []
    try:
        with open('json_filter_out.json', 'r') as json_settings:
            filters = json.load(json_settings)
    except(FileNotFoundError, json.JSONDecodeError):
        print('filters not found!')

    return render_template('partials/filtru-out.html', emitent=filters.get('emitent'), nr=filters.get('nr_emitent'), rep=filters.get('rep_to'),
        cont=filters.get('cont_int'), cont_ies=filters.get('cont_ies'), start=filters.get('int_start'), end=filters.get('int_end'))

@app.route('/apply_filter_both', methods=['POST'])
def apply_both():
    records_in = []
    records_out = []

    emitent = request.form.get('emitent', '').strip()
    nr_emitent = request.form.get('nr_issuer', '').strip()
    rep_to = request.form.get('to', '').strip()
    cont_int = request.form.get('input-des', '').strip()
    cont_ies = request.form.get('answer', '').strip()
    int_start = request.form.get('date_from', '').strip()
    int_end = request.form.get('date_to', '').strip()

    connection = reg_mod.get_connection()

    in_submitted = bool(request.form.get('in_'))
    out_submitted = bool(request.form.get('out_'))
    in_active = False
    out_active = False

    if in_submitted:
        with connection.cursor() as cursor:
            filters = {}
            conditions = []
            base_stmt = """SELECT iddoc, nrinreg, dtinreg FROM registru"""
            conditions.append(" 'inties' = 'INTRARE' ")
            if emitent:
                conditions.append("emitent = %s")
                filters['emitent'] = emitent
            if nr_emitent != "":
                conditions.append("nrinregemit = %s")
                filters['nr_emitent'] = nr_emitent
            if cont_int != "":
                conditions.append("continut_int = %s")
                filters['cont_int'] = cont_int
            if cont_ies != "":
                conditions.append("continut_ies = %s")
                filters['cont_ies'] = cont_ies
            if int_start and int_end != "":
                conditions.append("dtinreg BETWEEN %s AND %s")
                filters['int_start'] = int_start
                filters['int_end'] = int_end
            elif int_start != "":
                conditions.append("dtinreg >= %s")
                filters['int_start'] = int_start
            elif int_end != "":
                conditions.append("dtinreg <= %s")
                filters['int_end'] = int_end

            stmt = f"{base_stmt} WHERE {' AND '.join(conditions)}" if conditions else base_stmt
            in_active = bool(filters)

            cursor.execute(stmt,list(filters.values()))
            records_in = cursor.fetchall()

            with open ('json_filter_in.json','w') as outfile:
                json.dump(filters, outfile, indent=2) 

    if out_submitted:
        with connection.cursor() as cursor:
            conditions = []
            filters = {}
            base_stmt = "SELECT iddoc, nrinreg, dtinreg FROM registru"
            conditions.append(" 'inties' = 'IESIRE' ")
            if emitent:
                conditions.append("emitent = %s")
                filters['emitent'] = emitent
            if nr_emitent:
                conditions.append("nrinregemit = %s")
                filters['nr_emitent'] = nr_emitent
            if rep_to:
                conditions.append("repartizat = %s")
                filters['rep_to'] = rep_to
            if cont_int:
                conditions.append("continut_int = %s")
                filters['cont_int'] = cont_int
            if cont_ies:
                conditions.append("continut_ies = %s")
                filters['cont_ies'] = cont_ies
            if int_start and int_end != "":
                conditions.append("dtinreg BETWEEN %s AND %s")
                filters['int_start'] = int_start
                filters['int_end'] = int_end
            elif int_start != "":
                conditions.append("dtinreg >= %s")
                filters['int_start'] = int_start
            elif int_end != "":
                conditions.append("dtinreg <= %s")
                filters['int_end'] = int_end
    
            stmt=f"{base_stmt}  WHERE {' AND '.join(conditions)}" if conditions else base_stmt
            out_active = bool(filters)
    
            cursor.execute(stmt,list(filters.values()))
            records_out = cursor.fetchall()

            with open ('json_filter_out.json','w') as outfile:
                json.dump(filters, outfile, indent=2)

    filter_response = render_template(
        'partials/filtered_cards.html',
        in_submitted = in_submitted,
        out_submitted = out_submitted,
        in_active = in_active,
        out_active = out_active,
        records_in = records_in,
        records_out = records_out
    )

    comeback = render_template('partials/details-panel.html', modify=False)

    # f string, not jinja
    return f'''
            {filter_response}
            <div hx-swap-oob="innerHTML:.details-panel">
                {comeback}
            </div>
        '''

        
