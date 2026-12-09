from flask import render_template, request
from app import app, forms
import pandas_module as pd_mod
import registry_module as reg_mod
from datetime import timedelta, datetime, date
import json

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

        variables = []
        
        if emitent != "":
            stmt += " emitent = %s AND"
            variables.append(emitent)
        if nr_emitent != "":
            stmt += " nrinregemit = %s AND"
            variables.append(nr_emitent)
        if cont_int != "":
            stmt += " continut_int = %s AND"
            variables.append(cont_int)
        if cont_ies != "":
            stmt += " continut_ies = %s AND"
            variables.append(cont_ies)

        if int_start and int_end != "":
            stmt += "dtinreg BETWEEN %s AND %s"
            variables.append(int_start)
            variables.append(int_end)
        elif int_start != "":
            stmt += "dtinreg >= %s"
            variables.append(int_start)
        elif int_end != "":
            stmt += "dtinreg <= %s"
            variables.append(int_end)

        #[:-3 to remove last AND]
        if stmt[-3:] == 'AND':
            stmt = stmt[:-3]

        cursor.execute(stmt,(variables))
        records = cursor.fetchall()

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
        stmt = """SELECT iddoc, nrinreg, dtinreg FROM registru WHERE """

        variables = []

        if emitent != "":
            stmt += " emitent = %s AND"
            variables.append(emitent)
        if nr_emitent != "":
            stmt += "nr_emitent = %s AND"
            variables.append(nr_emitent)
        if rep_to != "":
            stmt += "repartizat = %s AND"
        if cont_int != "":
            stmt += " continut_int = %s AND"
            variables.append(cont_int)
        if cont_ies != "":
            stmt += " continut_ies = %s AND"
            variables.append(cont_ies)

        if int_start and int_end != "":
            stmt += "dtinreg BETWEEN %s AND %s"
            variables.append(int_start)
            variables.append(int_end)
        elif int_start != "":
            stmt += "dtinreg >= %s"
            variables.append(int_start)
        elif int_end != "":
            stmt += "dtinreg <= %s"
            variables.append(int_end)

        cursor.execute(stmt,(variables))
        records = cursor.fetchall()
        
    filtered_response = render_template('partials/filtered-cards.html', in_=True, records=records)
    comeback = render_template('partials/details-panel.html', modify=False)
    #does jinja render here or in html?
    return f''' 
            {filtered_response}
            <div hx-swap-oob="innerHTML:.details-panel">
                {comeback}
            </div>'''

