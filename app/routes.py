from flask import render_template, request
from app import app, forms
import pandas_module as pd_mod
import registry_module as reg_mod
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
def registru():
    df = pd_mod.get_registry_data()
    pd_mod.format_registry_data(df)
    nr_inreg_list = df['Număr']
    data_list = df['din data']

    return render_template('registru.html', title='Registru', nr_inreg_list=nr_inreg_list, data_list=data_list)

@app.route('/filter')
def filter():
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
    return render_template('reg-details.html')

#methods declare what type of request the route can handle
@app.route('/card-details', methods=['POST'])
def card_details():
    #request.form = dictionary style containing payload of request.
    #we use get() to not crash if a key does not exist.
    #to implement sql query for the actual document
    nr = request.form.get('number')
    date = request.form.get('datee')
    connection = reg_mod.get_connection()
    with connection.cursor() as cursor:
        stmt = """SELECT iddoc, nrinreg, dtinreg, subnrinreg, subdtinreg, inties, modintrare, tipintrare, termen_zile, termen_data, emitent, emailemitent, nrinregemit, dtinregemit, destinatar, emaildestinatar, compartiment_ies, continut_int,
            continut_ies, repartdanu,repartizat, dtrepar, tipiesire, modexp, solras_danu, solras_data, nrinregdest, dtinregdest, nrinreg_cnx, dtinreg_cnx, inddos, mot_anul, stare, utilizator, last_update FROM registru WHERE nrinreg=%s"""
        cursor.execute(stmt,(nr))
        record = cursor.fetchone()
        print(type(record))
    return render_template('card-details.html', document_number=nr, document_date=date, input_mode=record.get('modintrare'),
        type_mode=record.get('tipintrare'), issuer=record.get('emitent'), nr_issuer=record.get('nrinregemit'), period_days=record.get('termen_zile'),
        period_data=record.get('termen_data'), depart=record.get('repartdanu'), description_in=record.get('continut_int'), solutioned=record.get('solras_danu'),
        solutionated_data=record.get('solras_data'), description_out=record.get('continut_ies'), dest_nr=record.get('nrinregdest'), out_mode=record.get('tip_iesire'),
        nr_dest=record.get('nrinregdest'))

@app.route('/filter/in')
def filter_in():
    return render_template('filtru-in.html')

@app.route('/filter/in/response', methods=['POST'])
def filter_in_outcome():
    emitent = request.form.get('issuer', )
    nr_emitent = request.form.get('nr_issuer')
    cont_int = request.form.get('input_des')
    cont_ies = request.form.get('answer')
    int_start = request.form.get('date_from')
    int_end = request.form.get('date_to')

    connection = reg_mod.get_connection()
    with connection.cursor() as cursor:
        stmt = """SELECT iddoc, nrinreg, dtinreg, subnrinreg, subdtinreg, inties, modintrare, tipintrare, termen_zile, termen_data, emitent, emailemitent, nrinregemit, dtinregemit, destinatar, emaildestinatar, compartiment_ies, continut_int,
            continut_ies, repartdanu, repartizat, dtrepar, tipiesire, modexp, solras_danu, solras_data, nrinregdest, dtinregdest, nrinreg_cnx, dtinreg_cnx, inddos, mot_anul, stare, utilizator, last_update FROM registru WHERE """
        
    if emitent is not None: stmt += "emitent = %s"
    if nr_emitent is not None: stmt += "AND nrinregemit = %s"
    if cont_int is not None: stmt += "AND continut_int = %s"
    if cont_ies is not None: stmt += "AND continut_ies = %s"
    if int_start and int_end is not None: stmt += "AND dtinreg BETWEEN %s AND %s"
    else: 
        if int_start is not None: stmt += "AND dtinreg = %s"

    def not_None(x):
        return x is not None

    variables = [emitent, nr_emitent, cont_int, cont_ies, int_start, int_end]
    variables = filter(not_None, variables)
    cursor.execute(stmt,(variables))
    records = cursor.fetchone()

    return render_template('registru.html', doc_nr=records.get('nrinreg'), doc_date=records.get('dtinreg'))


@app.route('/filter/out')
def filter_out():
    return render_template('filtru-out.html')