
from kivy.clock import Clock
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.dropdown import DropDown
from kivy.uix.actionbar import ActionBar, ActionView, ActionPrevious, ActionButton, ActionGroup
from kivy.uix.image import Image
from kivy.core.window import Window
from kivy.uix.widget import Widget
from functools import partial
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import json, os
from kivy.event import EventDispatcher
from kivy.properties import ListProperty, NumericProperty, StringProperty, DictProperty, BooleanProperty
from datetime import date,datetime,timedelta
import calendar as pycal


def res_path(*parts):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, *parts)

class Localizer(EventDispatcher):
    language = StringProperty('de')
    translations = DictProperty({})
    _fallback_translations = {}
    fallback_language = 'en'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._locales_dir = os.path.join(res_path('locales'))
        self.load_language(self.language)

    def load_language(self, lang: str):
        self.language = lang
        self.translations = self._read_file(lang) or {}
        self._fallback_translations = self._read_file(self.fallback_language) or {}

    def tr(self, key: str, **kwargs) -> str:
        text = self.translations.get(key)
        if text is None:
            text = self._fallback_translations.get(key, key)
        try:
            return text.format(**kwargs) if kwargs else text
        except Exception:
            return text

    def _read_file(self, lang: str):
        path = os.path.join(self._locales_dir, f'{lang}.json')
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        print(f"[I18N] Sprachdatei nicht gefunden: {path}")
        return None

localizer = Localizer()
#---------------
#I18N classes
#---------------

class _I18NBase:
    tr_key = StringProperty('')
    format_args = DictProperty({})

    def _bind_i18n(self):
        localizer.bind(language=self._update_text, translations=self._update_text)
        self.bind(format_args=lambda *_: self._update_text())
        self.bind(tr_key=lambda *_: self._update_text())

    def _update_text(self, *args):
        pass

    def refresh_i18n(self):
        self._update_text()

class I18NLabel(_I18NBase, Label):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._bind_i18n()
        self._update_text()
    def _update_text(self, *args):
        self.text = localizer.tr(self.tr_key, **self.format_args)

class I18NButton(_I18NBase, Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._bind_i18n()
        self._update_text()
    def _update_text(self, *args):
        self.text = localizer.tr(self.tr_key, **self.format_args)

class I18NTextInput(_I18NBase, TextInput):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._bind_i18n()
        self._update_text()
    def _update_text(self, *args):
        self.hint_text = localizer.tr(self.tr_key, **self.format_args)

class I18NActionButton(_I18NBase, ActionButton):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._bind_i18n()
        self._update_text()
    def _update_text(self, *args):
        self.text = localizer.tr(self.tr_key, **self.format_args)

class I18NActionGroup(_I18NBase, ActionGroup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._bind_i18n()
        self._update_text()
    def _update_text(self, *args):
        self.text = localizer.tr(self.tr_key, **self.format_args)

class ImageButton(ButtonBehavior, Image):
    pass

conn = sqlite3.connect('FitnessApp.db')
cursor = conn.cursor()
cursor.execute('CREATE TABLE IF NOT EXISTS users (ID INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, workoutcount INTEGER)')
cursor.execute('CREATE TABLE IF NOT EXISTS workoutblueprints (userID INTEGER, workoutID INTEGER, workoutname TEXT, exerciseID INTEGER, sets INTEGER)')
cursor.execute('CREATE TABLE IF NOT EXISTS exercises(ID INTEGER PRIMARY KEY AUTOINCREMENT, userID INTEGER, exercisename TEXT UNIQUE, muscle_leg INTEGER, muscle_back INTEGER, muscle_chest INTEGER, muscle_shoulder INTEGER, muscle_arms INTEGER, muscle_core INTEGER, description TEXT)')
#cursor.execute('CREATE TABLE IF NOT EXISTS equipment(ID INTEGER PRIMARY KEY AUTOINCREMENT, equipmentname TEXT UNIQUE)')
#cursor.execute('CREATE TABLE IF NOT EXISTS equipmenttoexercises(equipmentID INTEGER, exerciseID INTEGER)')
cursor.execute('CREATE TABLE IF NOT EXISTS completedworkouts(ID INTEGER PRIMARY KEY AUTOINCREMENT, userID INTEGER, workoutID, workoutname TEXT, finishdate TEXT)')
cursor.execute('CREATE TABLE IF NOT EXISTS completedexercises(ID INTEGER PRIMARY KEY AUTOINCREMENT, userID INTEGER, workoutID, exerciseID INTEGER, weight REAL, reps INTEGER, breaktime TEXT)')
cursor.execute('CREATE TABLE IF NOT EXISTS plannedworkouts(ID INTEGER PRIMARY KEY AUTOINCREMENT, userID INTEGER, date TEXT, workoutID INTEGER, workoutname TEXT)')
conn.commit()


pycal.setfirstweekday(pycal.MONDAY)

class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.username = I18NTextInput(tr_key='login.username', multiline=False, size_hint_y=None, height='100')
        self.password = I18NTextInput(tr_key='login.password', password=True, multiline=False, size_hint_y=None, height='100')
        self.empty = Label()
        login_btn = I18NButton(tr_key='login.login', size_hint_y=None, height='150')
        login_btn.bind(on_press=self.login)
        register_btn = I18NButton(tr_key='login.register', size_hint_y=None, height='150')
        register_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'register'))
        layout.add_widget(self.username)
        layout.add_widget(self.password)
        layout.add_widget(self.empty)
        layout.add_widget(login_btn)
        layout.add_widget(register_btn)
        self.add_widget(layout)

    def login(self, instance):
        username = self.username.text.strip()
        pw = self.password.text
        if not username or not pw:
            self.empty.text = localizer.tr('login.error.missing')
            return
        cursor.execute('SELECT ID, password FROM users WHERE username=?', (username,))
        row = cursor.fetchone()
        if row and check_password_hash(row[1], pw):
            app = App.get_running_app()
            app.current_user = username
            app.current_ID = row[0]
            app.update_actionbar_title()
            self.manager.current = 'dashboard'
        else:
            self.empty.text = localizer.tr('login.error.invalid')

    def on_pre_enter(self, *args):
        self.username.text = ''
        self.password.text = ''
        self.empty.text = ''

class ChangePasswordScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.oldpassword = I18NTextInput(tr_key='change.oldpw', password=True, multiline=False, size_hint_y=None, height='100')
        self.newpassword = I18NTextInput(tr_key='change.newpw', password=True, multiline=False, size_hint_y=None, height='100')
        self.empty = Label(text='')
        change_btn = I18NButton(tr_key='change.submit', size_hint_y=None, height='150')
        change_btn.bind(on_press=self.change)
        back_btn = I18NButton(tr_key='change.back', size_hint_y=None, height='150')
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'dashboard'))
        layout.add_widget(self.oldpassword)
        layout.add_widget(self.newpassword)
        layout.add_widget(self.empty)
        layout.add_widget(change_btn)
        layout.add_widget(back_btn)
        self.add_widget(layout)

    def change(self, instance):
        app = App.get_running_app()
        username = app.current_user or ''
        if not username:
            self.empty.text = localizer.tr('login.error.missing')
            return
        oldpw = self.oldpassword.text
        newpw = self.newpassword.text
        cursor.execute('SELECT password FROM users WHERE username=?', (username,))
        row = cursor.fetchone()
        if row and check_password_hash(row[0], oldpw):
            if oldpw == newpw:
                self.empty.text = localizer.tr('change.error.same')
                return
            if len(newpw) < 6:
                self.empty.text = localizer.tr('register.error.shortpw')
                return
            hashed_newpw = generate_password_hash(newpw)
            try:
                cursor.execute('UPDATE users SET password=? WHERE username=?', (hashed_newpw, username))
                conn.commit()
                self.manager.current = 'dashboard'
            except sqlite3.IntegrityError:
                self.empty.text = localizer.tr('change.error.fail')
        else:
            self.empty.text = localizer.tr('change.error.wrong')

    def on_pre_enter(self, *args):
        self.empty.text = ''
        self.oldpassword.text = ''
        self.newpassword.text = ''

class RegisterScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.username = I18NTextInput(tr_key='login.username', multiline=False, size_hint_y=None, height='100')
        self.password = I18NTextInput(tr_key='login.password', password=True, multiline=False, size_hint_y=None, height='100')
        register_btn = I18NButton(tr_key='login.register', size_hint_y=None, height='150')
        self.empty = Label()
        register_btn.bind(on_press=self.register)
        back_btn = I18NButton(tr_key='change.back', size_hint_y=None, height='150')
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'login'))
        layout.add_widget(self.username)
        layout.add_widget(self.password)
        layout.add_widget(self.empty)
        layout.add_widget(register_btn)
        layout.add_widget(back_btn)
        self.add_widget(layout)

    def register(self, instance):
        uname = self.username.text.strip()
        pw = self.password.text
        if not uname or not pw:
            self.empty.text = localizer.tr('login.error.missing')
            return
        if len(pw) < 6:
            self.empty.text = localizer.tr('register.error.shortpw')
            return
        hashed_pw = generate_password_hash(pw)
        try:
            cursor.execute('INSERT INTO users (username, password, workoutcount) VALUES (?, ?, ?)', (uname, hashed_pw, 0))
            conn.commit()
            print(localizer.tr('register.success', name=uname))
            self.manager.current = 'login'
        except sqlite3.IntegrityError:
            self.empty.text = localizer.tr('register.error.exists')

    def on_pre_enter(self, *args):
        self.empty.text = ''
        self.username.text = ''
        self.password.text = ''

class DashboardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.sv = ScrollView(size_hint=(1, 1))
        self.workouts_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(6), padding=(0, dp(4)))
        self.workouts_layout.bind(minimum_height=self.workouts_layout.setter('height'))
        self.sv.add_widget(self.workouts_layout)
        self.bottom_navigation = BoxLayout(orientation='horizontal',size_hint_y=None, height=dp(100))

        createworkout_btn = I18NButton(tr_key='dashboard.createworkout', size_hint_y=None, height='100', pos_hint={"center_x": 0.5})
        createworkout_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'createworkout'))

        calendar_btn = I18NButton(tr_key='nav.calendar', size_hint_y=None, height='100', pos_hint={"center_x": 0.5})
        calendar_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'calendar'))

        statistics_btn = I18NButton(tr_key='nav.statistics', size_hint_y=None, height='100', pos_hint={"center_x": 0.5})
        statistics_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'statistics'))

        exercises_btn = I18NButton(tr_key='nav.exercises', size_hint_y=None, height='100', pos_hint={"center_x": 0.5})
        exercises_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'exercises'))

        startworkout_btn = I18NButton(tr_key='dashboard.startworkout', size_hint_y=None, height='100', pos_hint={"center_x": 0.5})
        startworkout_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'workout'))

        self.bottom_navigation.add_widget(createworkout_btn)
        self.bottom_navigation.add_widget(calendar_btn)
        self.bottom_navigation.add_widget(statistics_btn)
        self.bottom_navigation.add_widget(exercises_btn)
        self.workouts_layout.add_widget(startworkout_btn)
        self.layout.add_widget(self.sv)
        self.layout.add_widget(self.bottom_navigation)
        self.add_widget(self.layout)

    def on_enter(self, *args):
        current_ID = App.get_running_app().current_ID or 0
        self.layout.remove_widget(self.sv)
        self.workouts_layout.clear_widgets()
        cursor.execute('SELECT workoutname, workoutID FROM workoutblueprints WHERE userID = ? ORDER BY workoutID', (str(current_ID),))
        rows = cursor.fetchall()
        old = None
        for workoutname, workoutID in rows:
            if workoutID != old:
                self.workoutlayout_item = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(100))
                workout_btn = Button(text=str(workoutname), height=dp(100))
                def workoutpress(workoutID=workoutID):
                    App.get_running_app().current_workout = workoutID
                    setattr(self.manager, 'current', 'workout')
                workout_btn.bind(on_press=lambda x, workoutID=workoutID: workoutpress(workoutID))
                self.workoutlayout_item.add_widget(workout_btn)
                delete_btn = I18NButton(tr_key='common.delete', height=dp(100), size_hint_x=None, width=dp(100))
                def deletepress(workoutID=workoutID):
                    cursor.execute('DELETE FROM workoutblueprints WHERE workoutID='+str(workoutID))
                    conn.commit()
                    self.on_enter()
                delete_btn.bind(on_press=lambda x, workoutID=workoutID: deletepress(workoutID))
                self.workoutlayout_item.add_widget(delete_btn)
                self.workouts_layout.add_widget(self.workoutlayout_item)
                old = workoutID
        self.layout.add_widget(self.sv, len(self.children))

class CreateWorkoutScreen(Screen):
    items = []
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def createitem(self):
        exerciseitem = BoxLayout(orientation='horizontal', spacing=8)
        exerciseid = DropDown()
        cursor.execute('SELECT ID, exercisename FROM exercises')
        rows = cursor.fetchall()
        for exercise_count, (ID, exercisename) in enumerate(rows):
            exercises_btn = Button(text=exercisename, size_hint_y=None, height=50)
            def onselect(ID=ID, exercisename=exercisename):
                mainbutton.text = exercisename
                setid.text = str(ID)
                exerciseid.dismiss()
            exercises_btn.bind(on_release=lambda x, ID=ID, exercisename=exercisename: onselect(ID, exercisename))
            exerciseid.add_widget(exercises_btn)
        setid = Label(text = '0')
        mainbutton = I18NButton(tr_key='create.pickexercise')
        mainbutton.bind(on_release=exerciseid.open)
        exercisesetcount = Label(text='1')
        exerciseaddset = Button(text='+')
        exerciseremoveset = Button(text='-')

        def changesetcount(amount):
            new_value = int(exercisesetcount.text) + amount
            if new_value > 0:
                exercisesetcount.text = str(new_value)

        exerciseaddset.bind(on_press=lambda x: changesetcount(1))
        exerciseremoveset.bind(on_press=lambda x: changesetcount(-1))
        exercisedelete = I18NButton(tr_key='common.delete')
        exercisedelete.bind(on_press=lambda x: self.layout.remove_widget(exerciseitem))
        exerciseitem.add_widget(mainbutton)
        exerciseitem.add_widget(exerciseremoveset)
        exerciseitem.add_widget(exercisesetcount)
        exerciseitem.add_widget(exerciseaddset)
        exerciseitem.add_widget(exercisedelete)
        exerciseitem._setid_label = setid
        exerciseitem._setcount_label = exercisesetcount
        return exerciseitem

    def addworkout(self, instance):
        app = App.get_running_app()
        current_ID = getattr(app, 'current_ID', None)
        cursor.execute('SELECT ID, username, workoutcount FROM users WHERE ID=?', (current_ID,))
        row = cursor.fetchone()
        if not row:
            return
        new_count = (row[2] or 0) + 1
        cursor.execute('UPDATE users SET workoutcount=? WHERE ID=?', (new_count, row[0]))
        for exercise_count, (item) in enumerate(self.items):
            exerciseid = int(item._setid_label.text)
            sets = int(item._setcount_label.text)
            cursor.execute('INSERT INTO workoutblueprints (userID, workoutID, workoutname, exerciseID, sets) VALUES (?, ?, ?, ?, ?)',
                           (row[0], new_count, self.workoutname.text.strip(), exerciseid, sets))
        conn.commit()
        setattr(self.manager, 'current', 'dashboard')

    def on_pre_enter(self, *args):
        self.clear_widgets()
        self.items.clear()
        self.layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.header = BoxLayout(orientation='horizontal', spacing=10)
        self.footer = BoxLayout(orientation='horizontal', spacing=10)
        self.workoutname = I18NTextInput(tr_key='create.workoutname')
        self.header.add_widget(self.workoutname)
        self.addexercise_btn = I18NButton(tr_key='create.addexercise')
        def addexercise():
            item = self.createitem()
            self.items.append(item)
            self.layout.add_widget(item, len(self.children)+1)
        self.addexercise_btn.bind(on_press=lambda x: addexercise())
        back_btn = I18NButton(tr_key='common.cancel')
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'dashboard'))
        done_btn = I18NButton(tr_key='common.done')
        done_btn.bind(on_press=self.addworkout)
        self.layout.add_widget(self.header)
        self.layout.add_widget(self.addexercise_btn)
        addexercise()
        self.footer.add_widget(back_btn)
        self.footer.add_widget(done_btn)
        self.layout.add_widget(self.footer)
        self.add_widget(self.layout)

class WorkoutScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.exercise_set_pause_labels = []
        self.exercise_set_items = []
        self.workouttime_elapsed = 0
        self.breaktime_elapsed = 0
        self.workout_timer_event = None
        self.break_timer_event = Clock.schedule_interval(self.updatebreak_timer, 1)
        self.multi = FloatLayout()
        self.breakexercise = 0
        self.breakset = 0
        self.breaklayout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.header_label = I18NLabel(tr_key='workout.pause', size_hint_y=None, height='50',pos_hint={"center_y":0.9})
        self.breaklayout.add_widget(self.header_label)
        self.breaktimer_label = Label(text="00:00", size_hint_y=None, height='10', pos_hint={"center_y": 1})
        self.breaklayout.add_widget(self.breaktimer_label)
        self.nextexercise = I18NLabel(tr_key='workout.next_none', size_hint_y=None, height='30')
        self.empty = Label(text='')
        self.breaklayout.add_widget(self.nextexercise)
        self.breaklayout.add_widget(self.empty)
        breakback_btn = I18NButton(tr_key='common.done', size_hint_y=None, height='100', size_hint_x=None, width='300', pos_hint={"center_x": 0.5})
        breakback_btn.bind(on_press=self.stop_break)
        self.breaklayout.disabled = False
        self.breaklayout.add_widget(breakback_btn)

    def on_pre_enter(self, *args):
        app = App.get_running_app()
        current_workout = getattr(app, 'current_workout', None)
        self.clear_widgets()
        self.multi.clear_widgets()
        self.exercise_set_pause_labels = []
        current_ID = getattr(app, 'current_ID', None)
        cursor.execute('SELECT workoutblueprints.workoutname, exercises.exercisename, workoutblueprints.sets, workoutblueprints.exerciseID FROM workoutblueprints RIGHT JOIN exercises ON workoutblueprints.exerciseID = exercises.ID WHERE workoutblueprints.workoutID=? AND workoutblueprints.userID=?', (str(current_workout), str(current_ID)))
        rows = cursor.fetchall()
        self.layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.workout_name = next((r[0] for r in rows if r[0]), localizer.tr('workout.unknown_name'))
        self.workoutname_label = Label(text=self.workout_name, size_hint_y=None, height='50', pos_hint={"center_y": 0.9})
        self.timer_label = Label(text="00:00", size_hint_y=None, height='10', pos_hint={"center_y": 1})
        self.layout.add_widget(self.workoutname_label)
        self.layout.add_widget(self.timer_label)
        if self.workout_timer_event:
            Clock.unschedule(self.workout_timer_event)
        self.workout_timer_event = Clock.schedule_interval(self.update_timer, 1)
        self.workouttime_elapsed = 0

        for exercise_index, (workoutname, exercisename, sets_count, exerciseid) in enumerate(rows):
            exerciselayout = BoxLayout(orientation='horizontal')
            exercisename_label = Label(text=str(exercisename), size_hint_x=None, width=self.layout.width)
            exerciselayout.add_widget(exercisename_label)
            setslayout = BoxLayout(orientation='vertical')
            per_exercise_labels = []
            for set_index in range(sets_count):
                singlesetlayout = BoxLayout(orientation='horizontal')
                set_label = Label(text=f"{set_index+1}:")
                set_weight = I18NTextInput(tr_key='workout.weight', input_type='number', size_hint_y=None, height='35', pos_hint={"center_y": 0.5})
                set_reps = I18NTextInput(tr_key='workout.reps', input_type='number', size_hint_y=None, height='35', pos_hint={"center_y": 0.5})
                set_breaktime_layout = BoxLayout(orientation='horizontal')
                set_breaktime_header = I18NLabel(tr_key='workout.pause_short')
                set_breaktime = Label(text='00:00')
                per_exercise_labels.append(set_breaktime)

                def checkbox_active(ei, si, current_name, current_sets, checkbox, value):
                    if not value:
                        return
                    is_last_set_in_exercise = (si == current_sets - 1)
                    is_last_exercise = (ei == len(rows) - 1)
                    if is_last_exercise and is_last_set_in_exercise:
                        self.nextexercise.tr_key = 'workout.next_none'
                        return
                    elif is_last_set_in_exercise:
                        next_exercisename = rows[ei + 1][1]
                        self.nextexercise.tr_key = 'workout.next_exercise'
                        self.nextexercise.format_args = {'name': next_exercisename}
                    else:
                        self.nextexercise.tr_key = 'workout.next_exercise'
                        self.nextexercise.format_args = {'name': current_name}
                    self.layout.disabled = True
                    self.breaktimer_label.text = '00:00'
                    self.breakexercise = ei
                    self.breakset = si
                    self.breaktime_elapsed = 0
                    self.multi.add_widget(self.breaklayout)

                set_check = CheckBox()
                set_check.bind(active=partial(checkbox_active, exercise_index, set_index, exercisename, sets_count))
                set_breaktime_layout.add_widget(set_breaktime_header)
                set_breaktime_layout.add_widget(set_breaktime)
                singlesetlayout.add_widget(set_label)
                singlesetlayout.add_widget(set_weight)
                singlesetlayout.add_widget(set_reps)
                singlesetlayout.add_widget(set_breaktime_layout)
                singlesetlayout.add_widget(set_check)
                self.exercise_set_items.append(singlesetlayout)
                singlesetlayout._set_label = set_label
                singlesetlayout._set_weight = set_weight
                singlesetlayout._set_reps = set_reps
                singlesetlayout._set_breaktime = set_breaktime
                singlesetlayout._set_exerciseid = exerciseid
                setslayout.add_widget(singlesetlayout)

            self.exercise_set_pause_labels.append(per_exercise_labels)
            exerciselayout.add_widget(setslayout)
            self.layout.add_widget(exerciselayout)

        back_btn = I18NButton(tr_key='common.done', size_hint_y=None, height='100')
        back_btn.bind(on_press=self.stop_workout)
        self.layout.add_widget(back_btn)
        self.multi.add_widget(self.layout)
        self.add_widget(self.multi)

    def updatebreak_timer(self, dt):
        self.breaktime_elapsed += 1
        minutes = self.breaktime_elapsed // 60
        seconds = self.breaktime_elapsed % 60
        self.breaktimer_label.text = f"{minutes:02d}:{seconds:02d}"

    def stop_break(self, instance):
        self.layout.disabled = False
        ei = self.breakexercise
        si = self.breakset
        try:
            label = self.exercise_set_pause_labels[ei][si]
            label.text = self.breaktimer_label.text
        except Exception as e:
            print(f"Pause-Label für ({ei}, {si}) nicht gefunden: {e}")
        if self.breaklayout.parent is not None:
            self.multi.remove_widget(self.breaklayout)

    def stop_workout(self, instance):
        if self.workout_timer_event:
            Clock.unschedule(self.workout_timer_event)
            self.workout_timer_event = None
        app = App.get_running_app()
        current_ID = getattr(app, 'current_ID', None)
        current_workout = getattr(app, 'current_workout', None)
        cursor.execute('SELECT workoutID, workoutname FROM workoutblueprints WHERE workoutID=? AND userID=? ORDER BY workoutID', (str(current_workout), str(current_ID)))
        row = cursor.fetchone()
        workoutID = row[0]
        workoutname = row[1]
        today = date.today()
        cursor.execute('INSERT INTO completedworkouts (userID, workoutID, workoutname, finishdate) VALUES (?, ?, ?, ?)', (current_ID,workoutID,workoutname,str(today)))
        for items in self.exercise_set_items:
            cursor.execute('INSERT into completedexercises (userID, workoutID, exerciseID, weight, reps, breaktime) VALUES (?, ?, ?, ?, ?, ?)', (current_ID,workoutID,items._set_exerciseid,items._set_weight.text,items._set_reps.text,items._set_breaktime.text))
        setattr(self.manager, 'current', 'dashboard')
        self.workouttime_elapsed = 0

    def update_timer(self, dt):
        self.workouttime_elapsed += 1
        minutes = self.workouttime_elapsed // 60
        seconds = self.workouttime_elapsed % 60
        self.timer_label.text = f"{minutes:02d}:{seconds:02d}"

class CalendarScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.today = date.today()
        self.current_year = self.today.year
        self.current_month = self.today.month
        self.selected_date = None
        self.workouts_by_date = {}
        self.planned_by_date = {}
        self.day_buttons = {}
        self.layout = None
        self.month_label = None
        self.days_grid = None
        self.workouts_container = None
        self.planned_container = None
        self.plan_mainbtn = None
        self.plan_dropdown = None
        self.plan_button = None
        self._plan_selection = None  

    def on_pre_enter(self, *args):
        self._build_ui()
        self._load_db()
        self._render_calendar()
        self._auto_select_today_if_visible()
        self._update_plan_controls_state()

    def _build_ui(self):
        self.clear_widgets()
        root = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))

        nav = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(46), spacing=dp(6))
        btn_year_prev = Button(text='«', size_hint_x=None, width=dp(48))
        btn_month_prev = Button(text='‹', size_hint_x=None, width=dp(48))
        self.month_label = Label(text=self._month_title(), size_hint_x=1, bold=True)
        btn_month_next = Button(text='›', size_hint_x=None, width=dp(48))
        btn_year_next = Button(text='»', size_hint_x=None, width=dp(48))
        btn_year_prev.bind(on_press=lambda *_: (self._change_year(-1), self._update_plan_controls_state()))
        btn_month_prev.bind(on_press=lambda *_: (self._change_month(-1), self._update_plan_controls_state()))
        btn_month_next.bind(on_press=lambda *_: (self._change_month(+1), self._update_plan_controls_state()))
        btn_year_next.bind(on_press=lambda *_: (self._change_year(+1), self._update_plan_controls_state()))
        nav.add_widget(btn_year_prev)
        nav.add_widget(btn_month_prev)
        nav.add_widget(self.month_label)
        nav.add_widget(btn_month_next)
        nav.add_widget(btn_year_next)
        root.add_widget(nav)

        weekdays = GridLayout(cols=7, size_hint_y=None, height=dp(28), spacing=dp(4))
        for key in ('calendar.weekdays.mo','calendar.weekdays.tu','calendar.weekdays.we',
                    'calendar.weekdays.th','calendar.weekdays.fr','calendar.weekdays.sa','calendar.weekdays.su'):
            weekdays.add_widget(I18NLabel(tr_key=key))
        root.add_widget(weekdays)

        self.days_grid = GridLayout(cols=7, spacing=dp(4), size_hint_y=None)
        self.days_grid.height = dp(6 * 44)
        root.add_widget(self.days_grid)

        root.add_widget(I18NLabel(tr_key='calendar.finished', size_hint_y=None, height=dp(24)))
        sv = ScrollView(size_hint=(1, .35))
        self.workouts_container = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(6), padding=(0, dp(4)))
        self.workouts_container.bind(minimum_height=self.workouts_container.setter('height'))
        sv.add_widget(self.workouts_container)
        root.add_widget(sv)

        root.add_widget(I18NLabel(tr_key='calendar.planned', size_hint_y=None, height=dp(24)))
        sv2 = ScrollView(size_hint=(1, .35))
        self.planned_container = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(6), padding=(0, dp(4)))
        self.planned_container.bind(minimum_height=self.planned_container.setter('height'))
        sv2.add_widget(self.planned_container)
        root.add_widget(sv2)

        plan_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48), spacing=dp(8))
        self.plan_mainbtn = I18NButton(tr_key='calendar.plan.pick', size_hint_y=None, height=dp(48))
        self.plan_mainbtn.bind(on_release=lambda *_: self._open_dropdown())
        self.plan_button = I18NButton(tr_key='calendar.plan.button', size_hint_y=None, height=dp(48))
        self.plan_button.bind(on_press=lambda *_: self._plan_selected())
        plan_box.add_widget(self.plan_mainbtn)
        plan_box.add_widget(self.plan_button)
        root.add_widget(plan_box)

        back_btn = I18NButton(tr_key='common.done', size_hint_y=None, height=dp(44))
        back_btn.bind(on_press=lambda *_: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(back_btn)

        self.add_widget(root)
        localizer.bind(language=lambda *_: self._render_calendar())

    def _load_db(self):
        self._purge_past_plans()
        self.workouts_by_date = {}
        self.planned_by_date = {}
        app = App.get_running_app()
        current_ID = getattr(app, 'current_ID', None)

        try:
            cursor.execute('SELECT workoutname, finishdate FROM completedworkouts WHERE userID = ?', (str(current_ID),))
            rows_done = cursor.fetchall()
        except:
            rows_done = []
        for workoutname, finishdate in rows_done:
            d = self._parse_date_safe(finishdate)
            if d:
                self.workouts_by_date.setdefault(d, []).append(workoutname)

        try:
            cursor.execute('SELECT ID, date, workoutID, workoutname FROM plannedworkouts WHERE userID = ?', (str(current_ID),))
            rows_planned = cursor.fetchall()
        except:
            rows_planned = []
        for pid, dstr, wid, wname in rows_planned:
            d = self._parse_date_safe(dstr)
            if d:
                self.planned_by_date.setdefault(d, []).append((pid, wid, wname))

    def _purge_past_plans(self):
        today_str = self.today.isoformat()
        try:
            cursor.execute('DELETE FROM plannedworkouts WHERE date < ?', (today_str,))
            conn.commit()
        except Exception as e:
            print("[INFO] purge past plans failed:", e)

    def _render_calendar(self):
        self.days_grid.clear_widgets()
        self.day_buttons.clear()
        y, m = self.current_year, self.current_month
        self.month_label.text = self._month_title()
        weeks = pycal.monthcalendar(y, m)
        for week in weeks:
            for d in week:
                if d == 0:
                    self.days_grid.add_widget(Label(text=""))
                    continue
                cell_date = date(y, m, d)
                btn = Button(text=str(d), size_hint_y=None, height=dp(40), background_normal='')
                has_done = cell_date in self.workouts_by_date
                has_plan = cell_date in self.planned_by_date
                is_today = (cell_date == self.today)
                is_selected = (self.selected_date == cell_date)
                btn.background_color = self._cell_color(is_selected=is_selected, is_today=is_today, has_done=has_done, has_plan=has_plan)
                btn.bind(on_press=lambda _b, cd=cell_date: self._on_day_selected(cd))
                self.days_grid.add_widget(btn)
                self.day_buttons[cell_date] = btn
        self._render_lists()

    def _cell_color(self, is_selected, is_today, has_done, has_plan):
        if is_selected:
            return (0.80, 0.55, 0.15, 1)  # Gelb/Orange
        if is_today:
            return (0.25, 0.35, 0.55, 1)  # Blau
        if has_done:
            return (0.22, 0.55, 0.30, 1)  # Grün
        if has_plan:
            return (0.55, 0.30, 0.55, 1)  # Lila
        return (0.18, 0.18, 0.18, 1)

    def _render_lists(self):
        self._render_workout_list_for(self.selected_date)
        self._render_planned_list_for(self.selected_date)

    def _on_day_selected(self, day: date):
        self.selected_date = day
        self._refresh_day_highlights()
        self._render_lists()
        self._update_plan_controls_state()

    def _refresh_day_highlights(self):
        for d, btn in self.day_buttons.items():
            has_done = d in self.workouts_by_date
            has_plan = d in self.planned_by_date
            is_today = (d == self.today)
            is_selected = (d == self.selected_date)
            btn.background_color = self._cell_color(is_selected=is_selected, is_today=is_today, has_done=has_done, has_plan=has_plan)

    def _render_workout_list_for(self, day: date):
        self.workouts_container.clear_widgets()
        items = self.workouts_by_date.get(day, []) if day else []
        if not items:
            self.workouts_container.add_widget(I18NLabel(tr_key='calendar.none', size_hint_y=None, height=dp(26)))
            return
        for w in items:
            self.workouts_container.add_widget(Label(text=f"• {w}", size_hint_y=None, height=dp(24), halign='left', valign='middle'))

    def _render_planned_list_for(self, day: date):
        self.planned_container.clear_widgets()
        items = self.planned_by_date.get(day, []) if day else []
        if not items:
            self.planned_container.add_widget(I18NLabel(tr_key='calendar.plan.none', size_hint_y=None, height=dp(26)))
            return
        for (pid, wid, wname) in items:
            row = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(36), spacing=dp(6))
            row.add_widget(Label(text=f"• {wname}", size_hint_y=None, height=dp(36)))
            start_btn = I18NButton(tr_key='calendar.plan.start', size_hint_y=None, height=dp(36), size_hint_x=None, width=dp(110))
            start_btn.bind(on_press=lambda _x, pid=pid, wid=wid: self._start_planned_and_remove(pid, wid))
            rm = I18NButton(tr_key='calendar.plan.remove', size_hint_y=None, height=dp(36), size_hint_x=None, width=dp(110))
            rm.bind(on_press=lambda _x, pid=pid: self._remove_plan(pid))
            row.add_widget(start_btn)
            row.add_widget(rm)
            self.planned_container.add_widget(row)

    def _open_dropdown(self):
        if not self.selected_date:
            print(localizer.tr('calendar.plan.noday'))
            return
        if self._is_past(self.selected_date):
            print(localizer.tr('calendar.plan.past'))
            return

        self._plan_selection = None
        self.plan_mainbtn.tr_key = 'calendar.plan.pick'
        self.plan_mainbtn.format_args = {}
        self.plan_mainbtn.refresh_i18n()

        self.plan_dropdown = DropDown()
        app = App.get_running_app()
        current_ID = getattr(app, 'current_ID', None)
        cursor.execute('SELECT DISTINCT workoutID, workoutname FROM workoutblueprints WHERE userID = ? ORDER BY workoutID', (str(current_ID),))
        rows = cursor.fetchall()
        if not rows:
            b = Button(text=localizer.tr('calendar.plan.empty'), size_hint_y=None, height=dp(44))
            b.bind(on_release=lambda btn: self.plan_dropdown.dismiss())
            self.plan_dropdown.add_widget(b)
        else:
            for (wid, wname) in rows:
                b = Button(text=str(wname), size_hint_y=None, height=dp(44))
                def _choose(_btn, wid=wid, wname=wname):
                    self._plan_selection = (wid, wname)
                    self.plan_mainbtn.text = wname
                    self.plan_dropdown.dismiss()
                b.bind(on_release=_choose)
                self.plan_dropdown.add_widget(b)
        self.plan_dropdown.open(self.plan_mainbtn)

    def _plan_selected(self):
        if not self.selected_date:
            print(localizer.tr('calendar.plan.noday'))
            return
        if self._is_past(self.selected_date):
            print(localizer.tr('calendar.plan.past'))
            return
        if not self._plan_selection:
            print(localizer.tr('calendar.plan.invalid'))
            return

        app = App.get_running_app()
        current_ID = getattr(app, 'current_ID', None)
        wid, wname = self._plan_selection
        dstr = self.selected_date.isoformat()
        cursor.execute('INSERT INTO plannedworkouts (userID, date, workoutID, workoutname) VALUES (?, ?, ?, ?)', (current_ID, dstr, wid, wname))
        conn.commit()
        self.planned_by_date.setdefault(self.selected_date, []).append((cursor.lastrowid, wid, wname))
        self._render_planned_list_for(self.selected_date)
        self._refresh_day_highlights()
        print(localizer.tr('calendar.plan.success', name=wname, day=dstr))

    def _start_planned_and_remove(self, plan_id: int, workout_id: int):
        # aus DB entfernen
        cursor.execute('SELECT date FROM plannedworkouts WHERE ID=?', (plan_id,))
        row = cursor.fetchone()
        cursor.execute('DELETE FROM plannedworkouts WHERE ID=?', (plan_id,))
        conn.commit()
        if row:
            d = self._parse_date_safe(row[0])
            if d and d in self.planned_by_date:
                self.planned_by_date[d] = [x for x in self.planned_by_date[d] if x[0] != plan_id]
        # UI aktualisieren
        self._render_planned_list_for(self.selected_date)
        self._refresh_day_highlights()
        # Workout starten
        app = App.get_running_app()
        app.current_workout = workout_id
        self.manager.current = 'workout'

    def _remove_plan(self, plan_id: int):
        cursor.execute('SELECT date FROM plannedworkouts WHERE ID=?', (plan_id,))
        row = cursor.fetchone()
        cursor.execute('DELETE FROM plannedworkouts WHERE ID=?', (plan_id,))
        conn.commit()
        if row:
            d = self._parse_date_safe(row[0])
            if d and d in self.planned_by_date:
                self.planned_by_date[d] = [x for x in self.planned_by_date[d] if x[0] != plan_id]
                if d == self.selected_date:
                    self._render_planned_list_for(self.selected_date)
                self._refresh_day_highlights()

    def _change_month(self, delta: int):
        m = self.current_month + delta
        y = self.current_year
        while m < 1:
            m += 12
            y -= 1
        while m > 12:
            m -= 12
            y += 1
        self.current_month, self.current_year = m, y
        self._render_calendar()
        self.selected_date = None
        self._render_lists()

    def _change_year(self, delta: int):
        self.current_year += delta
        self._render_calendar()
        self.selected_date = None
        self._render_lists()

    def _month_title(self) -> str:
        month_name = localizer.tr(f'calendar.months.{self.current_month}')
        return f"{month_name} {self.current_year}"

    def _parse_date_safe(self, value):
        if value is None:
            return None
        s = str(value).strip()
        if not s:
            return None
        s = s.split(' ')[0]
        for fmt in ('%Y-%m-%d', '%d.%m.%Y', '%Y/%m/%d'):
            try:
                return datetime.strptime(s, fmt).date()
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(str(value)).date()
        except Exception:
            return None

    def _auto_select_today_if_visible(self):
        if self.today.year == self.current_year and self.today.month == self.current_month:
            self._on_day_selected(self.today)
        else:
            self._render_lists()

    def _is_past(self, d: date) -> bool:
        return bool(d and d < self.today)

    def _update_plan_controls_state(self):
        is_disabled = (self.selected_date is None) or self._is_past(self.selected_date)
        if self.plan_button:
            self.plan_button.disabled = is_disabled
        if self.plan_mainbtn:
            self.plan_mainbtn.disabled = is_disabled
            if is_disabled:
                try:
                    self.plan_mainbtn.tr_key = 'calendar.plan.pick'
                    self.plan_mainbtn.format_args = {}
                    self.plan_mainbtn.refresh_i18n()
                except:
                    pass

class StatisticsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical')
        self.add_widget(self.layout)
        self.header_label = I18NLabel(tr_key='statistics.header', size_hint_y=None, height=150)
        self.back_btn = I18NButton(tr_key='change.back', size_hint_y=None, height='150')
        self.back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'dashboard'))

    def on_pre_enter(self, *args):
        self.layout.clear_widgets()
        self.layout.add_widget(self.header_label)
        sv = ScrollView(size_hint=(1, 1))
        content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(10), padding=[dp(10), dp(10), dp(10), dp(10)])
        content.bind(minimum_height=content.setter('height'))

        self.muscle_group_container = FloatLayout(size_hint=(1, None), height=dp(420))

        app = App.get_running_app()
        current_ID = getattr(app, 'current_ID', None)
        cursor.execute(
            'SELECT exercises.muscle_leg, exercises.muscle_back, exercises.muscle_chest, exercises.muscle_shoulder, exercises.muscle_arms, exercises.muscle_core, completedexercises.weight, completedexercises.reps, completedexercises.breaktime '
            'FROM exercises RIGHT JOIN completedexercises ON exercises.ID = completedexercises.exerciseID WHERE completedexercises.userID=?',
            (str(current_ID),)
        )
        rows = cursor.fetchall()

        muscle_group_values = [0,0,0,0,0,0]
        total_weight = 0
        total_reps = 0
        total_breaktime = timedelta(seconds=0)
        total_sets = 0

        for muscle_leg, muscle_back, muscle_chest, muscle_shoulder, muscle_arms, muscle_core, weight, reps, breaktime in rows:
            if muscle_leg:
                muscle_group_values[0] += muscle_leg
            if muscle_back:
                muscle_group_values[1] += muscle_back
            if muscle_chest:
                muscle_group_values[2] += muscle_chest
            if muscle_shoulder:
                muscle_group_values[3] += muscle_shoulder
            if muscle_arms:
                muscle_group_values[4] += muscle_arms
            if muscle_core:
                muscle_group_values[5] += muscle_core
            total_sets += 1
            if weight and reps:
                try:
                    total_weight += float(weight) * float(reps)
                except:
                    pass
            if reps:
                try:
                    total_reps += int(reps)
                except:
                    pass
            try:
                dt = datetime.strptime(str(breaktime), "%M:%S")
                delta = timedelta(minutes=dt.minute, seconds=dt.second)
                total_breaktime += delta
            except:
                continue

        target_w, target_h = dp(500), dp(500)
        center_pos = {'center_x': 0.5, 'center_y': 0.5}

        default_img = Image(
            source=res_path('muscle_groups', 'muscle_default.png'),
            size_hint=(None, None),
            size=(target_w, target_h),
            pos_hint=center_pos,
            keep_ratio=True
        )
        self.muscle_group_container.add_widget(default_img)

        def muscle_overview_element(muscle_group):
            image_color = 10 - ((muscle_group_values[muscle_group] / 300) * 10)
            img = ImageButton(
                source=res_path('muscle_groups', f'muscle_{muscle_group}.png'),
                size_hint=(None, None),
                size=(target_w, target_h),
                pos_hint=center_pos,
                keep_ratio=True,
                color=(255, image_color, image_color, 1)
            )
            img.bind(on_press=lambda x: setattr(self.manager, 'current', 'dashboard'))
            return img

        for i in range(6):
            self.muscle_group_container.add_widget(muscle_overview_element(i))

        self.total_stats = BoxLayout(orientation='horizontal', size_hint_y=None, height=150)
        self.total_sets_label = I18NLabel(tr_key='statistics.total_sets', format_args={'n': total_sets})
        self.total_weight_label = I18NLabel(tr_key='statistics.total_weight', format_args={'kg': total_weight})
        self.total_reps_label = I18NLabel(tr_key='statistics.total_reps', format_args={'n': total_reps})
        self.total_breaktime_label = I18NLabel(tr_key='statistics.total_breaktime', format_args={'t': str(total_breaktime)})
        self.total_stats.add_widget(self.total_sets_label)
        self.total_stats.add_widget(self.total_weight_label)
        self.total_stats.add_widget(self.total_reps_label)
        self.total_stats.add_widget(self.total_breaktime_label)

        content.add_widget(self.muscle_group_container)
        content.add_widget(self.total_stats)

        sv.add_widget(content)
        self.layout.add_widget(sv)
        self.layout.add_widget(self.back_btn)

class ExercisesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.add_widget(self.layout)
        self.header_label = I18NLabel(tr_key='exercises.header', size_hint_y=None, height=100)
        self.add_exercise_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=100)
        self.exercisename_input = I18NTextInput(tr_key='exercises.name_hint')
        self.add_btn = I18NButton(tr_key='exercises.add')
        def add_press():
            cursor.execute('INSERT INTO exercises (exercisename, userID, muscle_leg, muscle_back, muscle_chest, muscle_shoulder, muscle_arms, muscle_core) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (self.exercisename_input.text,-1,0,0,0,0,0,0))
            conn.commit()
            self.on_enter()
        self.add_btn.bind(on_press=lambda x: add_press())
        self.add_exercise_layout.add_widget(self.exercisename_input)
        self.add_exercise_layout.add_widget(self.add_btn)
    
    def on_pre_enter(self, *args):
        self.exercisename_input.text = ''
        self.layout.clear_widgets()
        back_btn = I18NButton(tr_key='change.back', size_hint_y=None, height='150')
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'dashboard'))
        self.sv = ScrollView(size_hint=(1, 1))
        self.exercises_layout = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=[0, 0, 0, 8])
        self.exercises_layout.bind(minimum_height=self.exercises_layout.setter('height'))
        self.sv.add_widget(self.exercises_layout)
        app = App.get_running_app()
        current_ID = getattr(app, 'current_ID', None)
        cursor.execute('SELECT ID, exercisename, muscle_leg FROM exercises WHERE userID = ? OR userID = -1', (str(current_ID),))
        rows = cursor.fetchall()
        for ID, exercisename, muscle_leg in rows:
            exercise_item = BoxLayout(orientation='horizontal',size_hint_y=None,height=100)
            exercise_btn = Button(text=str(exercisename),size_hint_y=None,height=100)
            def open_detail(ex_id=ID):
                app = App.get_running_app()
                app.current_exercise_id = ex_id
                setattr(self.manager, 'current', 'exercise_detail')
            exercise_btn.bind(on_press=lambda *_: open_detail(ID))

            delete_btn = I18NButton(tr_key='common.delete', height=dp(100), size_hint_x=None, width=dp(100))
            def deletepress(ID=ID):
                cursor.execute('DELETE FROM exercises WHERE ID='+str(ID))
                conn.commit()
                self.on_enter()
            delete_btn.bind(on_press=lambda x, ID=ID: deletepress(ID))
            exercise_item.add_widget(exercise_btn)
            exercise_item.add_widget(delete_btn)
            self.exercises_layout.add_widget(exercise_item)
        self.layout.add_widget(self.header_label)
        self.layout.add_widget(self.sv)
        self.layout.add_widget(self.add_exercise_layout)
        self.layout.add_widget(back_btn)

class ExerciseDetailScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical', padding=10, spacing=10)

        self.title_label = Label(text='', size_hint_y=None, height=dp(60))

        self.sv = ScrollView(size_hint=(1, 1))
        self.desc_wrapper = BoxLayout(orientation='vertical', size_hint_y=None, padding=(0, dp(4)))
        self.desc_wrapper.bind(minimum_height=self.desc_wrapper.setter('height'))

        self.description_label = Label(
            text='',
        )
        def _wrap_desc(*_):
            self.description_label.text_size = (self.sv.width - dp(20), None)
            self.description_label.texture_update()
            self.description_label.height = self.description_label.texture_size[1]

        self.sv.bind(width=_wrap_desc)
        self.description_label.bind(texture_size=lambda *_: setattr(self.description_label, 'height', self.description_label.texture_size[1]))

        self.desc_wrapper.add_widget(self.description_label)
        self.sv.add_widget(self.desc_wrapper)

        back_btn = I18NButton(tr_key='change.back', size_hint_y=None, height=dp(60))
        back_btn.bind(on_press=lambda *_: setattr(self.manager, 'current', 'exercises'))

        self.layout.add_widget(self.title_label)
        self.layout.add_widget(self.sv)
        self.layout.add_widget(back_btn)
        self.add_widget(self.layout)

    def on_pre_enter(self, *args):
        app = App.get_running_app()
        exercise_id = getattr(app, 'current_exercise_id', None)
        if not exercise_id:
            setattr(self.manager, 'current', 'exercises')
            return
        try:
            cursor.execute('SELECT exercisename, description FROM exercises WHERE ID=?', (exercise_id,))
            row = cursor.fetchone()
        except Exception as e:
            print("[ERROR] Übung konnte nicht geladen werden:", e)
            row = None

        if row:
            name, description = row
            self.title_label.text = name or ''
            desc = (description or '').strip()
            if not desc:
                desc = "Keine Beschreibung vorhanden."
            self.description_label.text = desc
        else:
            self.title_label.text = ''
            self.description_label.text = "Keine Beschreibung vorhanden."


class MultiUserApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_user = None
        self.current_ID = None
        self.current_workout = None
        self.current_exercise_id = None
        self.action_prev = None
        self.sm = None

    def update_actionbar_title(self):
        if not self.action_prev:
            return
        if self.current_user:
            self.action_prev.title = f"{self.current_user}"
        else:
            self.action_prev.title = localizer.tr('app.title')

    def delete_user(self, *args):
        if not self.current_user:
            if self.sm:
                self.sm.current = 'login'
            print("[INFO] Kein Benutzer eingeloggt – Benutzer löschen nicht möglich.")
            return
        cursor.execute('SELECT ID FROM users WHERE username=?', (self.current_user,))
        row = cursor.fetchone()
        if row:
            cursor.execute('DELETE FROM workoutblueprints WHERE userID=?', (row[0],))
            conn.commit()
            cursor.execute('DELETE FROM users WHERE username=?', (self.current_user,))
            conn.commit()
            print(f"[INFO] Benutzer '{self.current_user}' gelöscht.")
        self.current_user = None
        self.update_actionbar_title()
        if self.sm:
            self.sm.current = 'login'

    def change_password(self, *args):
        if not self.current_user:
            if self.sm:
                self.sm.current = 'login'
            print("[INFO] Kein Benutzer eingeloggt – Passwort ändern nicht möglich.")
            return
        if self.sm:
            self.sm.current = 'changepassword'

    def logout(self, *args):
        self.current_user = None
        self.update_actionbar_title()
        if self.sm:
            self.sm.current = 'login'

    def build(self):
        self.sm = ScreenManager()
        self.sm.add_widget(LoginScreen(name='login'))
        self.sm.add_widget(RegisterScreen(name='register'))
        self.sm.add_widget(ChangePasswordScreen(name='changepassword'))
        self.sm.add_widget(DashboardScreen(name='dashboard'))
        self.sm.add_widget(CreateWorkoutScreen(name='createworkout'))
        self.sm.add_widget(WorkoutScreen(name='workout'))
        self.sm.add_widget(CalendarScreen(name='calendar'))
        self.sm.add_widget(StatisticsScreen(name='statistics'))
        self.sm.add_widget(ExercisesScreen(name='exercises'))
        self.sm.add_widget(ExerciseDetailScreen(name='exercise_detail'))

        root = BoxLayout(orientation='vertical')
        actionbar = ActionBar(pos_hint={'top': 1})
        av = ActionView(use_separator=True)
        self.icon_dir = os.path.join(res_path('Sample_User_Icon.png'))
        self.action_prev = ActionPrevious(app_icon=self.icon_dir, title=localizer.tr('app.title'), with_previous=False)
        av.add_widget(self.action_prev)

        user_group = I18NActionGroup(tr_key='common.user', mode='spinner')
        logout_btn = I18NActionButton(tr_key='common.logout')
        logout_btn.bind(on_press=self.logout)
        user_group.add_widget(logout_btn)
        change_pw_btn = I18NActionButton(tr_key='user.change_password')
        change_pw_btn.bind(on_press=self.change_password)
        user_group.add_widget(change_pw_btn)
        delete_btn = I18NActionButton(tr_key='common.delete')
        delete_btn.bind(on_press=self.delete_user)
        user_group.add_widget(delete_btn)
        av.add_widget(user_group)

        lang_group = I18NActionGroup(tr_key='common.language', mode='spinner')
        lang_group.add_widget(I18NActionButton(tr_key='lang.english', on_press=lambda x: (localizer.load_language('en'), self.update_actionbar_title())))
        lang_group.add_widget(I18NActionButton(tr_key='lang.german', on_press=lambda x: (localizer.load_language('de'), self.update_actionbar_title())))
        lang_group.add_widget(I18NActionButton(tr_key='lang.spanish', on_press=lambda x: (localizer.load_language('es'), self.update_actionbar_title())))
        av.add_widget(lang_group)

        actionbar.add_widget(av)
        root.add_widget(actionbar)
        root.add_widget(self.sm)
        self.update_actionbar_title()
        return root

if __name__ == '__main__':
    MultiUserApp().run()
