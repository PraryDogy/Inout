class Lng:
	CURRENT_LNG_INDEX = 0

	@classmethod
	def init_lang(cls, lng_index: int):
		cls.CURRENT_LNG_INDEX = lng_index
		for key, value in vars(cls).copy().items():
			if isinstance(value, tuple):
				setattr(cls, key, value[lng_index])

	# ---------- общие ----------
	copy = ("Копировать", "Copy")
	cut = ("Вырезать", "Cut")
	paste = ("Вставить", "Paste")
	attention = ("Внимание", "Attention")
	confirm = ("Подтвердить", "Confirm")
	cancel = ("Отмена", "Cancel")
	save = ("Сохранить", "Save")

	# ---------- главное окно и левое меню ----------
	new_user = ("Новый пользователь", "New user")
	select_user = ("Выбрать пользователя", "Select user")
	edit_user = ("Редактировать", "Edit")
	schedule = ("Расписание", "Schedule")
	work_debt = ("Осталось отработать", "Hours left to work")
	overtime = ("Переработка", "Overtime")

	# ---------- новый пользователь ----------
	user_name = ("Имя пользователя", "User name")
	shift_start = ("Начало смены", "Shift start")
	shift_end = ("Конец смены", "Shift end")
	name_empty = ("Введите имя пользователя", "Enter a user name")
	name_exists = ("Пользователь с таким именем уже есть", "A user with this name already exists")
	shift_end_before_start = (
		"Конец смены должен быть позже начала",
		"Shift end must be later than shift start",
	)

	# ---------- таблица: заголовки ----------
	col_weekday = ("День недели", "Weekday")
	col_date = ("Дата", "Date")
	col_arrival = ("Приход", "Arrival")
	col_departure = ("Уход", "Departure")
	col_debt = ("Задолженность", "Debt")

	# ---------- таблица: дни недели (0 = понедельник) ----------
	weekday_0 = ("Понедельник", "Monday")
	weekday_1 = ("Вторник", "Tuesday")
	weekday_2 = ("Среда", "Wednesday")
	weekday_3 = ("Четверг", "Thursday")
	weekday_4 = ("Пятница", "Friday")
	weekday_5 = ("Суббота", "Saturday")
	weekday_6 = ("Воскресенье", "Sunday")

	# ---------- таблица: месяцы (родительный падеж) ----------
	month_1 = ("января", "January")
	month_2 = ("февраля", "February")
	month_3 = ("марта", "March")
	month_4 = ("апреля", "April")
	month_5 = ("мая", "May")
	month_6 = ("июня", "June")
	month_7 = ("июля", "July")
	month_8 = ("августа", "August")
	month_9 = ("сентября", "September")
	month_10 = ("октября", "October")
	month_11 = ("ноября", "November")
	month_12 = ("декабря", "December")
	erase = ("Стереть", "Erase")