from wtforms import Form, BooleanField, StringField, PasswordField, validators, SubmitField

class LoginForm(Form):
    username = StringField('username', [validators.Length(min=4, max=25)])
    password = PasswordField('password', [validators.DataRequired(), validators.Length(min=4, max=30)])
