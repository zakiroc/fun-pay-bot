import logging
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
import uuid
from datetime import datetime

# Настройка логирования
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Хранилище данных (в продакшене используйте базу данных)
users_data = {}
deals_data = {}
balances = {}
admin_users = set()  # Множество ID админов

# URL для логотипов
LOGO_URL = "https://yt3.googleusercontent.com/ytc/AIdro_k_0ybvJJo5fzMWtC_iKbcsXEQsSKOUlfcE8xOSWXuzcQ=s900-c-k-c0x00ffffff-no-rj"
PAYMENT_RECEIPT_LOGO_URL = "https://img.icons8.com/color/1200/paid.jpg"  # Замените на ваш URL для чека

# Тексты на разных языках
TEXTS = {
    'ru': {
        'welcome': '👋 <b>Добро пожаловать в FunPay Bot!</b>\n\n✨ Этот бот поможет вам безопасно проводить сделки с NFT подарками в Telegram.\n\n🔒 Все сделки защищены системой FunPay',
        'main_menu': '📱 <b>Главное меню</b>\n\nВыберите нужную опцию:',
        'admin_menu': '👑 <b>Админ панель</b>\n\nУправление ботом:',
        'add_balance': '💰 Пополнить баланс',
        'user_stats': '📊 Статистика',
        'requisites': '💳 Реквизиты',
        'add_ton': '➕ Добавить TON',
        'change_ton': '✏️ Изменить TON',
        'add_bank': '➕ Добавить карту',
        'change_rus_card': '✏️ Изменить RU карту',
        'change_uzb_card': '✏️ Изменить UZ карту',
        'ref_link': '🔗 Реферальная ссылка',
        'language': '🌐 Язык',
        'create_deal': '📝 Создать сделку',
        'balance': '💰 Баланс',
        'my_deals': '📋 Мои сделки',
        'support': '🆘 Поддержка',
        'website': '🌐 Наш сайт',
        'admin_panel': '👑 Админ панель',
        'send_ton': '📮 <b>Добавление TON кошелька</b>\n\n🔷 Отправьте ваш TON адрес в формате:\n\n<code>UQ...</code> или <code>EQ...</code>\n\n<i>Пример: UQAbc123...</i>',
        'ton_saved': '✅ <b>TON кошелек успешно сохранен!</b>\n\n🔷 Адрес: <code>{}</code>',
        'ton_updated': '✅ <b>TON кошелек успешно обновлен!</b>\n\n🔷 Новый адрес: <code>{}</code>',
        'invalid_ton': '❌ <b>Неверный формат TON адреса!</b>\n\n✅ Правильный формат:\n• Начинается с UQ или EQ\n• Длина 48 символов\n\n<i>Пример: UQAbc123...</i>\n\nПопробуйте еще раз:',
        'send_rus_card': '📮 <b>Добавление российской карты</b>\n\n🇷🇺 Отправьте номер карты в формате:\n\n<code>1234 5678 9012 3456</code>\n\n<i>16 цифр (можно с пробелами)</i>',
        'send_uzb_card': '📮 <b>Добавление узбекской карты</b>\n\n🇺🇿 Отправьте номер карты в формате:\n\n<code>8600 1234 5678 9012</code>\n\n<i>16 цифр (можно с пробелами)</i>',
        'card_saved': '✅ <b>Банковская карта успешно сохранена!</b>\n\n💳 Номер: <code>{}</code>',
        'card_updated': '✅ <b>Банковская карта успешно обновлена!</b>\n\n💳 Новый номер: <code>{}</code>',
        'invalid_card': '❌ <b>Неверный формат номера карты!</b>\n\n✅ Правильный формат:\n• 16 цифр\n• Можно с пробелами\n\n<i>Пример: 1234 5678 9012 3456</i>\n\nПопробуйте еще раз:',
        'your_ref': '🔗 <b>Ваша реферальная ссылка:</b>\n\n<code>{}</code>\n\n📤 Поделитесь этой ссылкой с друзьями!',
        'choose_lang': '🌐 <b>Выбор языка</b>\n\nВыберите предпочитаемый язык:',
        'lang_changed': '✅ Язык успешно изменен!',
        'choose_payment': '💳 <b>Создание сделки - Шаг 1/3</b>\n\n<b>Выберите метод получения оплаты:</b>',
        'ton_wallet': '🔷 TON кошелек',
        'rus_card': '🇷🇺 Российская карта',
        'uzb_card': '🇺🇿 Узбекская карта',
        'stars': '⭐ Telegram Stars',
        'enter_amount': '💰 <b>Создание сделки - Шаг 2/3</b>\n\n<b>Метод оплаты:</b> {}\n\nВведите сумму сделки:\n\n<i>Только числа (например: 100 или 150.50)</i>',
        'enter_gift': '📦 <b>Создание сделки - Шаг 3/3</b>\n\n<b>Метод оплаты:</b> {}\n<b>Сумма:</b> {} {}\n\nОпишите NFT подарок:\n\n<i>Например: Premium Telegram Gift или Star</i>',
        'deal_created': '🎯 <b>Сделка успешно создана!</b>\n\n' +
                        '━━━━━━━━━━━━━━━━\n' +
                        '🆔 <b>Токен:</b> <code>{}</code>\n' +
                        '👤 <b>Продавец:</b> @{}\n' +
                        '💰 <b>Сумма:</b> {} {}\n' +
                        '📦 <b>Товар:</b> {}\n' +
                        '💳 <b>Метод:</b> {}\n' +
                        '💳 <b>Реквизиты:</b> {}\n' +
                        '⏰ <b>Создано:</b> {}\n' +
                        '━━━━━━━━━━━━━━━━\n\n' +
                        '🔗 <b>Ссылка для покупателя:</b>\n{}\n\n' +
                        '💡 Отправьте ссылку покупателю и ожидайте его присоединения к сделке.\n\n' +
                        '🔔 Вы получите уведомление, когда покупатель перейдет по ссылке.',
        'deal_info_buyer': '📋 <b>Информация о сделке</b>\n\n' +
                           '━━━━━━━━━━━━━━━━\n' +
                           '🆔 <b>Токен:</b> <code>{}</code>\n' +
                           '👤 <b>Продавец:</b> @{}\n' +
                           '💰 <b>Сумма:</b> {} {}\n' +
                           '📦 <b>Товар:</b> {}\n' +
                           '💳 <b>Метод:</b> {}\n' +
                           '💳 <b>Реквизиты:</b> {}\n' +
                           '━━━━━━━━━━━━━━━━\n\n' +
                           '💡 <i>Нажмите кнопку ниже для оплаты</i>',
        'buyer_joined': '🔔 <b>Новое уведомление!</b>\n\n👤 Покупатель @{} присоединился к сделке\n\n🆔 Токен: <code>{}</code>\n\n⏳ Ожидайте оплату...',
        'pay_button': '💰 Оплатить сделку',
        'confirm_payment': '⚠️ <b>Подтверждение оплаты</b>\n\n💰 Сумма: {} {}\n💳 С баланса будет списано: {} {}\n\n✅ Подтвердить оплату?',
        'confirm_yes': '✅ Да, оплатить',
        'confirm_no': '❌ Отмена',
        'payment_success': '✅ <b>Оплата подтверждена!</b>\n\n💰 С вашего баланса списано: {} {}\n\n⏳ <i>Ожидайте передачи подарка от @FunDealsRelayer</i>\n\n📱 Продавец получил уведомление\n\n🧾 <b>Чек для продавца:</b>\n<code>Сделка #{}\nСумма: {} {}\nОплачено: {}</code>\n\n📤 Отправьте этот чек продавцу',
        'seller_notif': '💰 <b>Оплата получена!</b>\n\n' +
                        '━━━━━━━━━━━━━━━━\n' +
                        '👤 <b>Покупатель:</b> @{}\n' +
                        '🆔 <b>Токен:</b> <code>{}</code>\n' +
                        '💰 <b>Сумма:</b> {} {}\n' +
                        '📦 <b>Товар:</b> {}\n' +
                        '💳 <b>Метод оплаты:</b> {}\n' +
                        '⏰ <b>Оплачено:</b> {}\n' +
                        '━━━━━━━━━━━━━━━━\n\n' +
                        '💵 <b>На ваш баланс зачислено:</b> {} {}\n\n' +
                        '⚠️ <b>ВАЖНО:</b> Передайте NFT подарок @FunDealsRelayer!\n\n' +
                        '📤 После передачи нажмите "Подтвердить"',
        'insufficient_funds': '❌ <b>Недостаточно средств!</b>\n\n💰 Ваш баланс: {} {}\n💸 Требуется: {} {}\n\n💡 Пополните баланс и попробуйте снова',
        'your_balance': '💰 <b>Ваш баланс</b>\n\n💵 TON: <b>{} TON</b>\n💵 RUB: <b>{} RUB</b>\n💵 UZS: <b>{} UZS</b>\n\n💡 <i>Для пополнения обратитесь к администратору</i>',
        'current_requisites': '💳 <b>Текущие реквизиты</b>\n\n',
        'ton_address': '🔷 <b>TON кошелек:</b>\n<code>{}</code>\n\n',
        'rus_card_num': '🇷🇺 <b>Российская карта:</b>\n<code>{}</code>\n\n',
        'uzb_card_num': '🇺🇿 <b>Узбекская карта:</b>\n<code>{}</code>\n\n',
        'no_requisites': '<i>❌ Реквизиты не добавлены</i>\n\n💡 Добавьте реквизиты для создания сделок',
        'back': '⬅️ Назад',
        'to_main': '🏠 Главное меню',
        'cancel': '❌ Отмена',
        'deal_token': 'Токен сделки',
        'invalid_amount': '❌ <b>Неверный формат суммы!</b>\n\n✅ Введите число (например: 100 или 150.50)\n\nПопробуйте еще раз:',
        'requisites_menu': '💳 <b>Управление реквизитами</b>\n\n{}Выберите действие:',
        'cancel_deal': '❌ Отказаться от сделки',
        'cancel_reason': '📝 <b>Отказ от сделки</b>\n\nУкажите причину отказа:\n\n<i>Например: Не устраивает цена, передумал и т.д.</i>',
        'enter_user_id': '👤 <b>Пополнение баланса</b>\n\nВведите ID пользователя:',
        'choose_currency': '💱 <b>Выберите валюту:</b>',
        'enter_balance_amount': '💰 Введите сумму для пополнения:\n\n<i>Только числа (например: 100 или 150.50)</i>',
        'balance_added': '✅ <b>Баланс успешно пополнен!</b>\n\n👤 Пользователь: <code>{}</code>\n💰 Сумма: {} {}\n💵 Новый баланс: {} {}',
        'user_not_found': '❌ Пользователь не найден!\n\nПопробуйте еще раз:',
        'balance_notif': '💰 <b>Пополнение баланса</b>\n\nВаш баланс пополнен на {} {}!\n\n💵 Новый баланс: {} {}',
        'deal_cancelled_buyer': '❌ <b>Сделка отменена</b>\n\n🆔 Токен: <code>{}</code>\n\n✅ Вы успешно отказались от сделки',
        'deal_cancelled_seller': '❌ <b>Покупатель отменил сделку!</b>\n\n' +
                                 '━━━━━━━━━━━━━━━━\n' +
                                 '👤 <b>Покупатель:</b> @{}\n' +
                                 '🆔 <b>Токен:</b> <code>{}</code>\n' +
                                 '💰 <b>Сумма:</b> {} {}\n' +
                                 '📦 <b>Товар:</b> {}\n' +
                                 '📋 <b>Причина отказа:</b>\n<i>{}</i>\n' +
                                 '━━━━━━━━━━━━━━━━',
        'no_requisites_create': '⚠️ <b>Реквизиты не добавлены!</b>\n\nДля создания сделки необходимо добавить хотя бы один способ оплаты.\n\n💡 Добавьте реквизиты сейчас:',
        'add_requisites_first': '➕ Добавить реквизиты',
        'support_info': '🆘 <b>Поддержка</b>\n\nЕсли у вас возникли вопросы или проблемы, обратитесь к нашей службе поддержки:\n\n📧 Email: support@funpay.com\n👤 Техническая поддержка: @funpay_support',
        'website_info': '🌐 <b>Наш сайт</b>\n\nПосетите наш официальный сайт для получения дополнительной информации:\n\n🔗 https://funpay.com',
        'payment_receipt': '🧾 <b>Чек об оплате</b>\n\n' +
                           '━━━━━━━━━━━━━━━━\n' +
                           '🆔 <b>Токен:</b> <code>{}</code>\n' +
                           '👤 <b>Продавец:</b> @{}\n' +
                           '👤 <b>Покупатель:</b> @{}\n' +
                           '💰 <b>Сумма:</b> {} {}\n' +
                           '📦 <b>Товар:</b> {}\n' +
                           '💳 <b>Метод:</b> {}\n' +
                           '⏰ <b>Оплачено:</b> {}\n' +
                           '━━━━━━━━━━━━━━━━\n\n' +
                           '✅ <b>Оплата успешно завершена!</b>',
        'confirm_transfer': '✅ Подтвердить передачу',
        'transfer_confirmed': '✅ <b>Передача подтверждена!</b>\n\n📦 NFT подарок успешно передан покупателю.\n\n🆔 Токен сделки: <code>{}</code>',
        'gift_received': '🎁 <b>Подарок получен!</b>\n\n' +
                         '━━━━━━━━━━━━━━━━\n' +
                         '👤 <b>Продавец:</b> @{}\n' +
                         '🆔 <b>Токен:</b> <code>{}</code>\n' +
                         '📦 <b>Товар:</b> {}\n' +
                         '━━━━━━━━━━━━━━━━\n\n' +
                         '✅ <b>Сделка завершена успешно!</b>',
    },
    'en': {
        'welcome': '👋 <b>Welcome to FunPay Bot!</b>\n\n✨ This bot will help you safely conduct NFT gift deals in Telegram.\n\n🔒 All deals are protected by FunPay system',
        'main_menu': '📱 <b>Main Menu</b>\n\nChoose an option:',
        'admin_menu': '👑 <b>Admin Panel</b>\n\nBot management:',
        'add_balance': '💰 Add balance',
        'user_stats': '📊 Statistics',
        'requisites': '💳 Payment details',
        'add_ton': '➕ Add TON',
        'change_ton': '✏️ Change TON',
        'add_bank': '➕ Add card',
        'change_rus_card': '✏️ Change RU card',
        'change_uzb_card': '✏️ Change UZ card',
        'ref_link': '🔗 Referral link',
        'language': '🌐 Language',
        'create_deal': '📝 Create deal',
        'balance': '💰 Balance',
        'my_deals': '📋 My deals',
        'support': '🆘 Support',
        'website': '🌐 Our website',
        'admin_panel': '👑 Admin panel',
        'send_ton': '📮 <b>Adding TON wallet</b>\n\n🔷 Send your TON address in format:\n\n<code>UQ...</code> or <code>EQ...</code>\n\n<i>Example: UQAbc123...</i>',
        'ton_saved': '✅ <b>TON wallet saved successfully!</b>\n\n🔷 Address: <code>{}</code>',
        'ton_updated': '✅ <b>TON wallet updated successfully!</b>\n\n🔷 New address: <code>{}</code>',
        'invalid_ton': '❌ <b>Invalid TON address format!</b>\n\n✅ Correct format:\n• Starts with UQ or EQ\n• 48 characters length\n\n<i>Example: UQAbc123...</i>\n\nTry again:',
        'send_rus_card': '📮 <b>Adding Russian card</b>\n\n🇷🇺 Send card number in format:\n\n<code>1234 5678 9012 3456</code>\n\n<i>16 digits (spaces allowed)</i>',
        'send_uzb_card': '📮 <b>Adding Uzbek card</b>\n\n🇺🇿 Send card number in format:\n\n<code>8600 1234 5678 9012</code>\n\n<i>16 digits (spaces allowed)</i>',
        'card_saved': '✅ <b>Bank card saved successfully!</b>\n\n💳 Number: <code>{}</code>',
        'card_updated': '✅ <b>Bank card updated successfully!</b>\n\n💳 New number: <code>{}</code>',
        'invalid_card': '❌ <b>Invalid card number format!</b>\n\n✅ Correct format:\n• 16 digits\n• Spaces allowed\n\n<i>Example: 1234 5678 9012 3456</i>\n\nTry again:',
        'your_ref': '🔗 <b>Your referral link:</b>\n\n<code>{}</code>\n\n📤 Share this link with friends!',
        'choose_lang': '🌐 <b>Language selection</b>\n\nChoose your preferred language:',
        'lang_changed': '✅ Language changed successfully!',
        'choose_payment': '💳 <b>Create deal - Step 1/3</b>\n\n<b>Choose payment method:</b>',
        'ton_wallet': '🔷 TON wallet',
        'rus_card': '🇷🇺 Russian card',
        'uzb_card': '🇺🇿 Uzbek card',
        'stars': '⭐ Telegram Stars',
        'enter_amount': '💰 <b>Create deal - Step 2/3</b>\n\n<b>Payment method:</b> {}\n\nEnter deal amount:\n\n<i>Numbers only (example: 100 or 150.50)</i>',
        'enter_gift': '📦 <b>Create deal - Step 3/3</b>\n\n<b>Payment method:</b> {}\n<b>Amount:</b> {} {}\n\nDescribe NFT gift:\n\n<i>Example: Premium Telegram Gift or Star</i>',
        'deal_created': '🎯 <b>Deal created successfully!</b>\n\n' +
                        '━━━━━━━━━━━━━━━━\n' +
                        '🆔 <b>Token:</b> <code>{}</code>\n' +
                        '👤 <b>Seller:</b> @{}\n' +
                        '💰 <b>Amount:</b> {} {}\n' +
                        '📦 <b>Product:</b> {}\n' +
                        '💳 <b>Method:</b> {}\n' +
                        '💳 <b>Details:</b> {}\n' +
                        '⏰ <b>Created:</b> {}\n' +
                        '━━━━━━━━━━━━━━━━\n\n' +
                        '🔗 <b>Buyer link:</b>\n{}\n\n' +
                        '💡 Send the link to buyer and wait for them to join the deal.\n\n' +
                        '🔔 You will get notification when buyer follows the link.',
        'deal_info_buyer': '📋 <b>Deal information</b>\n\n' +
                           '━━━━━━━━━━━━━━━━\n' +
                           '🆔 <b>Token:</b> <code>{}</code>\n' +
                           '👤 <b>Seller:</b> @{}\n' +
                           '💰 <b>Amount:</b> {} {}\n' +
                           '📦 <b>Product:</b> {}\n' +
                           '💳 <b>Method:</b> {}\n' +
                           '💳 <b>Details:</b> {}\n' +
                           '━━━━━━━━━━━━━━━━\n\n' +
                           '💡 <i>Click button below to pay</i>',
        'buyer_joined': '🔔 <b>New notification!</b>\n\n👤 Buyer @{} joined the deal\n\n🆔 Token: <code>{}</code>\n\n⏳ Waiting for payment...',
        'pay_button': '💰 Pay deal',
        'confirm_payment': '⚠️ <b>Payment confirmation</b>\n\n💰 Amount: {} {}\n💳 Will be deducted from balance: {} {}\n\n✅ Confirm payment?',
        'confirm_yes': '✅ Yes, pay',
        'confirm_no': '❌ Cancel',
        'payment_success': '✅ <b>Payment confirmed!</b>\n\n💰 Deducted from your balance: {} {}\n\n⏳ <i>Wait for gift transfer from @FunDealsRelayer</i>\n\n📱 Seller got notification\n\n🧾 <b>Receipt for seller:</b>\n<code>Deal #{}\nAmount: {} {}\nPaid: {}</code>\n\n📤 Send this receipt to seller',
        'seller_notif': '💰 <b>Payment received!</b>\n\n' +
                        '━━━━━━━━━━━━━━━━\n' +
                        '👤 <b>Buyer:</b> @{}\n' +
                        '🆔 <b>Token:</b> <code>{}</code>\n' +
                        '💰 <b>Amount:</b> {} {}\n' +
                        '📦 <b>Product:</b> {}\n' +
                        '💳 <b>Payment method:</b> {}\n' +
                        '⏰ <b>Paid:</b> {}\n' +
                        '━━━━━━━━━━━━━━━━\n\n' +
                        '💵 <b>Added to your balance:</b> {} {}\n\n' +
                        '⚠️ <b>IMPORTANT:</b> Transfer NFT gift to @FunDealsRelayer!\n\n' +
                        '📤 After transfer click "Confirm"',
        'insufficient_funds': '❌ <b>Insufficient funds!</b>\n\n💰 Your balance: {} {}\n💸 Required: {} {}\n\n💡 Top up balance and try again',
        'your_balance': '💰 <b>Your balance</b>\n\n💵 TON: <b>{} TON</b>\n💵 RUB: <b>{} RUB</b>\n💵 UZS: <b>{} UZS</b>\n\n💡 <i>Contact administrator for top-up</i>',
        'current_requisites': '💳 <b>Current payment details</b>\n\n',
        'ton_address': '🔷 <b>TON wallet:</b>\n<code>{}</code>\n\n',
        'rus_card_num': '🇷🇺 <b>Russian card:</b>\n<code>{}</code>\n\n',
        'uzb_card_num': '🇺🇿 <b>Uzbek card:</b>\n<code>{}</code>\n\n',
        'no_requisites': '<i>❌ No payment details added</i>\n\n💡 Add payment details to create deals',
        'back': '⬅️ Back',
        'to_main': '🏠 Main menu',
        'cancel': '❌ Cancel',
        'deal_token': 'Deal token',
        'invalid_amount': '❌ <b>Invalid amount format!</b>\n\n✅ Enter number (example: 100 or 150.50)\n\nTry again:',
        'requisites_menu': '💳 <b>Manage payment details</b>\n\n{}Choose action:',
        'cancel_deal': '❌ Cancel deal',
        'cancel_reason': '📝 <b>Deal cancellation</b>\n\nSpecify cancellation reason:\n\n<i>Example: Price not suitable, changed mind etc.</i>',
        'enter_user_id': '👤 <b>Add balance</b>\n\nEnter user ID:',
        'choose_currency': '💱 <b>Choose currency:</b>',
        'enter_balance_amount': '💰 Enter amount to add:\n\n<i>Numbers only (example: 100 or 150.50)</i>',
        'balance_added': '✅ <b>Balance added successfully!</b>\n\n👤 User: <code>{}</code>\n💰 Amount: {} {}\n💵 New balance: {} {}',
        'user_not_found': '❌ User not found!\n\nTry again:',
        'balance_notif': '💰 <b>Balance top-up</b>\n\nYour balance topped up by {} {}!\n\n💵 New balance: {} {}',
        'deal_cancelled_buyer': '❌ <b>Deal cancelled</b>\n\n🆔 Token: <code>{}</code>\n\n✅ You successfully cancelled the deal',
        'deal_cancelled_seller': '❌ <b>Buyer cancelled the deal!</b>\n\n' +
                                 '━━━━━━━━━━━━━━━━\n' +
                                 '👤 <b>Buyer:</b> @{}\n' +
                                 '🆔 <b>Token:</b> <code>{}</code>\n' +
                                 '💰 <b>Amount:</b> {} {}\n' +
                                 '📦 <b>Product:</b> {}\n' +
                                 '📋 <b>Cancellation reason:</b>\n<i>{}</i>\n' +
                                 '━━━━━━━━━━━━━━━━',
        'no_requisites_create': '⚠️ <b>No payment details added!</b>\n\nTo create deal you need to add at least one payment method.\n\n💡 Add payment details now:',
        'add_requisites_first': '➕ Add payment details',
        'support_info': '🆘 <b>Support</b>\n\nIf you have questions or problems, contact our support service:\n\n📧 Email: support@funpay.com\n👤 Technical support: @funpay_support',
        'website_info': '🌐 <b>Our website</b>\n\nVisit our official website for more information:\n\n🔗 https://funpay.com',
        'payment_receipt': '🧾 <b>Payment receipt</b>\n\n' +
                           '━━━━━━━━━━━━━━━━\n' +
                           '🆔 <b>Token:</b> <code>{}</code>\n' +
                           '👤 <b>Seller:</b> @{}\n' +
                           '👤 <b>Buyer:</b> @{}\n' +
                           '💰 <b>Amount:</b> {} {}\n' +
                           '📦 <b>Product:</b> {}\n' +
                           '💳 <b>Method:</b> {}\n' +
                           '⏰ <b>Paid:</b> {}\n' +
                           '━━━━━━━━━━━━━━━━\n\n' +
                           '✅ <b>Payment completed successfully!</b>',
        'confirm_transfer': '✅ Confirm transfer',
        'transfer_confirmed': '✅ <b>Transfer confirmed!</b>\n\n📦 NFT gift successfully transferred to buyer.\n\n🆔 Deal token: <code>{}</code>',
        'gift_received': '🎁 <b>Gift received!</b>\n\n' +
                         '━━━━━━━━━━━━━━━━\n' +
                         '👤 <b>Seller:</b> @{}\n' +
                         '🆔 <b>Token:</b> <code>{}</code>\n' +
                         '📦 <b>Product:</b> {}\n' +
                         '━━━━━━━━━━━━━━━━\n\n' +
                         '✅ <b>Deal completed successfully!</b>',
    },
    'uz': {
        'welcome': '👋 <b>FunPay Botiga xush kelibsiz!</b>\n\n✨ Ushbu bot sizga Telegramda NFT sovgʻa bitimlarini xavfsiz oʻtkazishda yordam beradi.\n\n🔒 Barcha bitimlar FunPay tizimi bilan himoyalangan',
        'main_menu': '📱 <b>Asosiy menyu</b>\n\nKerakli variantni tanlang:',
        'admin_menu': '👑 <b>Admin panel</b>\n\nBot boshqaruvi:',
        'add_balance': '💰 Balansni toʻldirish',
        'user_stats': '📊 Statistika',
        'requisites': '💳 Toʻlov tafsilotlari',
        'add_ton': '➕ TON qoʻshish',
        'change_ton': '✏️ TONni oʻzgartirish',
        'add_bank': '➕ Karta qoʻshish',
        'change_rus_card': '✏️ RU kartani oʻzgartirish',
        'change_uzb_card': '✏️ UZ kartani oʻzgartirish',
        'ref_link': '🔗 Referal havolasi',
        'language': '🌐 Til',
        'create_deal': '📝 Bitim yaratish',
        'balance': '💰 Balans',
        'my_deals': '📋 Mening bitimlarim',
        'support': '🆘 Yordam',
        'website': '🌐 Bizning vebsayt',
        'admin_panel': '👑 Admin panel',
        'send_ton': '📮 <b>TON hamyon qoʻshish</b>\n\n🔷 TON manzilingizni formatda yuboring:\n\n<code>UQ...</code> yoki <code>EQ...</code>\n\n<i>Misol: UQAbc123...</i>',
        'ton_saved': '✅ <b>TON hamyon muvaffaqiyatli saqlandi!</b>\n\n🔷 Manzil: <code>{}</code>',
        'ton_updated': '✅ <b>TON hamyon muvaffaqiyatli yangilandi!</b>\n\n🔷 Yangi manzil: <code>{}</code>',
        'invalid_ton': '❌ <b>Notoʻgʻri TON manzil formati!</b>\n\n✅ Toʻgʻri format:\n• UQ yoki EQ dan boshlanadi\n• 48 belgi uzunlik\n\n<i>Misol: UQAbc123...</i>\n\nQayta urinib koʻring:',
        'send_rus_card': '📮 <b>Rossiya kartasi qoʻshish</b>\n\n🇷🇺 Karta raqamini formatda yuboring:\n\n<code>1234 5678 9012 3456</code>\n\n<i>16 raqam (boʻshliqlar bilan)</i>',
        'send_uzb_card': '📮 <b>Oʻzbekiston kartasi qoʻshish</b>\n\n🇺🇿 Karta raqamini formatda yuboring:\n\n<code>8600 1234 5678 9012</code>\n\n<i>16 raqam (boʻshliqlar bilan)</i>',
        'card_saved': '✅ <b>Bank kartasi muvaffaqiyatli saqlandi!</b>\n\n💳 Raqam: <code>{}</code>',
        'card_updated': '✅ <b>Bank kartasi muvaffaqiyatli yangilandi!</b>\n\n💳 Yangi raqam: <code>{}</code>',
        'invalid_card': '❌ <b>Notoʻgʻri karta raqam formati!</b>\n\n✅ Toʻgʻri format:\n• 16 raqam\n• Boʻshliqlar bilan\n\n<i>Misol: 1234 5678 9012 3456</i>\n\nQayta urinib koʻring:',
        'your_ref': '🔗 <b>Sizning referal havolangiz:</b>\n\n<code>{}</code>\n\n📤 Ushbu havolani doʻstlaringiz bilan ulashing!',
        'choose_lang': '🌐 <b>Til tanlash</b>\n\nOʻzingizga qulay tilni tanlang:',
        'lang_changed': '✅ Til muvaffaqiyatli oʻzgartirildi!',
        'choose_payment': '💳 <b>Bitim yaratish - 1/3 qadam</b>\n\n<b>Toʻlov usulini tanlang:</b>',
        'ton_wallet': '🔷 TON hamyon',
        'rus_card': '🇷🇺 Rossiya kartasi',
        'uzb_card': '🇺🇿 Oʻzbekiston kartasi',
        'stars': '⭐ Telegram Stars',
        'enter_amount': '💰 <b>Bitim yaratish - 2/3 qadam</b>\n\n<b>Toʻlov usuli:</b> {}\n\nBitim miqdorini kiriting:\n\n<i>Faqat raqamlar (misol: 100 yoki 150.50)</i>',
        'enter_gift': '📦 <b>Bitim yaratish - 3/3 qadam</b>\n\n<b>Toʻlov usuli:</b> {}\n<b>Miqdor:</b> {} {}\n\nNFT sovgʻani tasvirlang:\n\n<i>Misol: Premium Telegram Gift yoki Star</i>',
        'deal_created': '🎯 <b>Bitim muvaffaqiyatli yaratildi!</b>\n\n' +
                        '━━━━━━━━━━━━━━━━\n' +
                        '🆔 <b>Token:</b> <code>{}</code>\n' +
                        '👤 <b>Sotuvchi:</b> @{}\n' +
                        '💰 <b>Miqdor:</b> {} {}\n' +
                        '📦 <b>Mahsulot:</b> {}\n' +
                        '💳 <b>Usul:</b> {}\n' +
                        '💳 <b>Tafsilotlar:</b> {}\n' +
                        '⏰ <b>Yaratildi:</b> {}\n' +
                        '━━━━━━━━━━━━━━━━\n\n' +
                        '🔗 <b>Xaridor uchun havola:</b>\n{}\n\n' +
                        '💡 Havolani xaridorga yuboring va ularning bitimga qoʻshilishini kuting.\n\n' +
                        '🔔 Xaridor havolaga oʻtganida sizga bildirishnoma keladi.',
        'deal_info_buyer': '📋 <b>Bitim maʼlumoti</b>\n\n' +
                           '━━━━━━━━━━━━━━━━\n' +
                           '🆔 <b>Token:</b> <code>{}</code>\n' +
                           '👤 <b>Sotuvchi:</b> @{}\n' +
                           '💰 <b>Miqdor:</b> {} {}\n' +
                           '📦 <b>Mahsulot:</b> {}\n' +
                           '💳 <b>Usul:</b> {}\n' +
                           '💳 <b>Tafsilotlar:</b> {}\n' +
                           '━━━━━━━━━━━━━━━━\n\n' +
                           '💡 <i>Toʻlov uchun quyidagi tugmani bosing</i>',
        'buyer_joined': '🔔 <b>Yangi bildirishnoma!</b>\n\n👤 Xaridor @{} bitimga qoʻshildi\n\n🆔 Token: <code>{}</code>\n\n⏳ Toʻlov kutilmoqda...',
        'pay_button': '💰 Bitimni toʻlash',
        'confirm_payment': '⚠️ <b>Toʻlovni tasdiqlash</b>\n\n💰 Miqdor: {} {}\n💳 Balansdan yechib olinadi: {} {}\n\n✅ Toʻlovni tasdiqlaysizmi?',
        'confirm_yes': '✅ Ha, toʻlash',
        'confirm_no': '❌ Bekor qilish',
        'payment_success': '✅ <b>Toʻlov tasdiqlandi!</b>\n\n💰 Balansingizdan yechib olindi: {} {}\n\n⏳ <i>Sovgʻa uzatilishini @FunDealsRelayer dan kuting</i>\n\n📱 Sotuvchiga bildirishnoma yuborildi\n\n🧾 <b>Sotuvchi uchun kvitansiya:</b>\n<code>Bitim #{}\nMiqdor: {} {}\nToʻlangan: {}</code>\n\n📤 Ushbu kvitansiyani sotuvchiga yuboring',
        'seller_notif': '💰 <b>Toʻlov qabul qilindi!</b>\n\n' +
                        '━━━━━━━━━━━━━━━━\n' +
                        '👤 <b>Xaridor:</b> @{}\n' +
                        '🆔 <b>Token:</b> <code>{}</code>\n' +
                        '💰 <b>Miqdor:</b> {} {}\n' +
                        '📦 <b>Mahsulot:</b> {}\n' +
                        '💳 <b>Toʻlov usuli:</b> {}\n' +
                        '⏰ <b>Toʻlangan:</b> {}\n' +
                        '━━━━━━━━━━━━━━━━\n\n' +
                        '💵 <b>Balansingizga qoʻshildi:</b> {} {}\n\n' +
                        '⚠️ <b>MUHIM:</b> NFT sovgʻani @FunDealsRelayer ga uzating!\n\n' +
                        '📤 Uzatgandan soʻng "Tasdiqlash" ni bosing',
        'insufficient_funds': '❌ <b>Mablagʻ yetarli emas!</b>\n\n💰 Sizning balans: {} {}\n💸 Talab qilinadi: {} {}\n\n💡 Balansni toʻldiring va qayta urinib koʻring',
        'your_balance': '💰 <b>Sizning balansingiz</b>\n\n💵 TON: <b>{} TON</b>\n💵 RUB: <b>{} RUB</b>\n💵 UZS: <b>{} UZS</b>\n\n💡 <i>Toʻldirish uchun administratorga murojaat qiling</i>',
        'current_requisites': '💳 <b>Joriy toʻlov tafsilotlari</b>\n\n',
        'ton_address': '🔷 <b>TON hamyon:</b>\n<code>{}</code>\n\n',
        'rus_card_num': '🇷🇺 <b>Rossiya kartasi:</b>\n<code>{}</code>\n\n',
        'uzb_card_num': '🇺🇿 <b>Oʻzbekiston kartasi:</b>\n<code>{}</code>\n\n',
        'no_requisites': '<i>❌ Toʻlov tafsilotlari qoʻshilmagan</i>\n\n💡 Bitim yaratish uchun toʻlov tafsilotlarini qoʻshing',
        'back': '⬅️ Orqaga',
        'to_main': '🏠 Asosiy menyu',
        'cancel': '❌ Bekor qilish',
        'deal_token': 'Bitim tokeni',
        'invalid_amount': '❌ <b>Notoʻgʻri miqdor formati!</b>\n\n✅ Raqam kiriting (misol: 100 yoki 150.50)\n\nQayta urinib koʻring:',
        'requisites_menu': '💳 <b>Toʻlov tafsilotlarini boshqarish</b>\n\n{}Harakatni tanlang:',
        'cancel_deal': '❌ Bitimni bekor qilish',
        'cancel_reason': '📝 <b>Bitimni bekor qilish</b>\n\nBekor qilish sababini koʻrsating:\n\n<i>Misol: Narx mos kelmaydi, fikrimni oʻzgartirdim va h.k.</i>',
        'enter_user_id': '👤 <b>Balans toʻldirish</b>\n\nFoydalanuvchi ID sini kiriting:',
        'choose_currency': '💱 <b>Valyutani tanlang:</b>',
        'enter_balance_amount': '💰 Qoʻshish miqdorini kiriting:\n\n<i>Faqat raqamlar (misol: 100 yoki 150.50)</i>',
        'balance_added': '✅ <b>Balans muvaffaqiyatli toʻldirildi!</b>\n\n👤 Foydalanuvchi: <code>{}</code>\n💰 Miqdor: {} {}\n💵 Yangi balans: {} {}',
        'user_not_found': '❌ Foydalanuvchi topilmadi!\n\nQayta urinib koʻring:',
        'balance_notif': '💰 <b>Balans toʻldirish</b>\n\nBalansingiz {} {} ga toʻldirildi!\n\n💵 Yangi balans: {} {}',
        'deal_cancelled_buyer': '❌ <b>Bitim bekor qilindi</b>\n\n🆔 Token: <code>{}</code>\n\n✅ Siz bitimni muvaffaqiyatli bekor qildingiz',
        'deal_cancelled_seller': '❌ <b>Xaridor bitimni bekor qildi!</b>\n\n' +
                                 '━━━━━━━━━━━━━━━━\n' +
                                 '👤 <b>Xaridor:</b> @{}\n' +
                                 '🆔 <b>Token:</b> <code>{}</code>\n' +
                                 '💰 <b>Miqdor:</b> {} {}\n' +
                                 '📦 <b>Mahsulot:</b> {}\n' +
                                 '📋 <b>Bekor qilish sababi:</b>\n<i>{}</i>\n' +
                                 '━━━━━━━━━━━━━━━━',
        'no_requisites_create': '⚠️ <b>Toʻlov tafsilotlari qoʻshilmagan!</b>\n\nBitim yaratish uchun kamida bitta toʻlov usulini qoʻshishingiz kerak.\n\n💡 Toʻlov tafsilotlarini hozir qoʻshing:',
        'add_requisites_first': '➕ Toʻlov tafsilotlarini qoʻshish',
        'support_info': '🆘 <b>Yordam</b>\n\nAgar savollaringiz yoki muammolaringiz boʻlsa, yordam xizmatimizga murojaat qiling:\n\n📧 Email: support@funpay.com\n👤 Texnik yordam: @funpay_support',
        'website_info': '🌐 <b>Bizning vebsayt</b>\n\nQoʻshimcha maʼlumot olish uchun rasmiy vebsaytimizga tashrif buyuring:\n\n🔗 https://funpay.com',
        'payment_receipt': '🧾 <b>Toʻlov kvitansiyasi</b>\n\n' +
                           '━━━━━━━━━━━━━━━━\n' +
                           '🆔 <b>Token:</b> <code>{}</code>\n' +
                           '👤 <b>Sotuvchi:</b> @{}\n' +
                           '👤 <b>Xaridor:</b> @{}\n' +
                           '💰 <b>Miqdor:</b> {} {}\n' +
                           '📦 <b>Mahsulot:</b> {}\n' +
                           '💳 <b>Usul:</b> {}\n' +
                           '⏰ <b>Toʻlangan:</b> {}\n' +
                           '━━━━━━━━━━━━━━━━\n\n' +
                           '✅ <b>Toʻlov muvaffaqiyatli yakunlandi!</b>',
        'confirm_transfer': '✅ Uzatishni tasdiqlash',
        'transfer_confirmed': '✅ <b>Uzatish tasdiqlandi!</b>\n\n📦 NFT sovgʻasi xaridorga muvaffaqiyatli uzatildi.\n\n🆔 Bitim tokeni: <code>{}</code>',
        'gift_received': '🎁 <b>Sovgʻa qabul qilindi!</b>\n\n' +
                         '━━━━━━━━━━━━━━━━\n' +
                         '👤 <b>Sotuvchi:</b> @{}\n' +
                         '🆔 <b>Token:</b> <code>{}</code>\n' +
                         '📦 <b>Mahsulot:</b> {}\n' +
                         '━━━━━━━━━━━━━━━━\n\n' +
                         '✅ <b>Bitim muvaffaqiyatli yakunlandi!</b>',
    }
}


def get_user_lang(user_id):
    return users_data.get(user_id, {}).get('lang', 'ru')


def t(user_id, key):
    lang = get_user_lang(user_id)
    return TEXTS.get(lang, TEXTS['ru']).get(key, TEXTS['ru'].get(key, key))


def validate_ton_address(address):
    """Проверка TON адреса"""
    if not address:
        return False
    address = address.strip()
    if (address.startswith('UQ') or address.startswith('EQ')) and len(address) == 48:
        return True
    return False


def validate_card_number(card_number):
    """Проверка номера карты"""
    if not card_number:
        return False
    digits = re.sub(r'\s+', '', card_number)
    if re.match(r'^\d{16}$', digits):
        return True
    return False


def format_card_number(card_number):
    """Форматирование номера карты"""
    digits = re.sub(r'\s+', '', card_number)
    return f"{digits[:4]} {digits[4:8]} {digits[8:12]} {digits[12:]}"


def get_requisites_display(user_id, payment_method):
    """Получить отображение реквизитов для метода оплаты"""
    requisites = users_data[user_id].get('requisites', {})

    if payment_method == 'ton' and 'ton' in requisites:
        return requisites['ton']
    elif payment_method == 'rus_card' and 'rus_card' in requisites:
        return requisites['rus_card']
    elif payment_method == 'uzb_card' and 'uzb_card' in requisites:
        return requisites['uzb_card']
    elif payment_method == 'stars':
        return "⭐ Telegram Stars"

    return t(user_id, 'no_requisites')


def has_requisites_for_payment(user_id, payment_method):
    """Проверить наличие реквизитов для метода оплаты"""
    requisites = users_data[user_id].get('requisites', {})

    if payment_method == 'ton':
        return 'ton' in requisites
    elif payment_method == 'rus_card':
        return 'rus_card' in requisites
    elif payment_method == 'uzb_card':
        return 'uzb_card' in requisites
    elif payment_method == 'stars':
        return True

    return False


async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int, edit=False):
    """Показать главное меню"""
    keyboard = [
        [InlineKeyboardButton(t(user_id, 'requisites'), callback_data='requisites')],
        [InlineKeyboardButton(t(user_id, 'create_deal'), callback_data='create_deal')],
        [InlineKeyboardButton(t(user_id, 'balance'), callback_data='balance'),
         InlineKeyboardButton(t(user_id, 'my_deals'), callback_data='my_deals')],
        [InlineKeyboardButton(t(user_id, 'ref_link'), callback_data='ref_link'),
         InlineKeyboardButton(t(user_id, 'language'), callback_data='language')],
        [InlineKeyboardButton(t(user_id, 'support'), callback_data='support'),
         InlineKeyboardButton(t(user_id, 'website'), callback_data='website')]
    ]

    # Добавляем кнопку админ панели для админов
    if user_id in admin_users:
        keyboard.append([InlineKeyboardButton(t(user_id, 'admin_panel'), callback_data='admin_panel')])

    reply_markup = InlineKeyboardMarkup(keyboard)

    if edit and update.callback_query:
        await update.callback_query.edit_message_text(
            t(user_id, 'main_menu'),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    else:
        message = update.message if update.message else update.callback_query.message
        await message.reply_text(
            t(user_id, 'main_menu'),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )


async def send_welcome_with_logo(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int):
    """Отправить приветственное сообщение с логотипом"""
    try:
        await update.message.reply_photo(
            photo=LOGO_URL,
            caption=t(user_id, 'welcome'),
            parse_mode='HTML'
        )
    except Exception as e:
        logger.error(f"Error sending logo: {e}")
        await update.message.reply_text(
            t(user_id, 'welcome'),
            parse_mode='HTML'
        )

    await show_main_menu(update, context, user_id)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    # Инициализация пользователя
    if user_id not in users_data:
        users_data[user_id] = {'lang': 'ru', 'requisites': {}}
        balances[user_id] = {
            'TON': 0.0,
            'RUB': 0.0,
            'UZS': 0.0
        }

    # Проверка на deal_ в параметрах
    if context.args and context.args[0].startswith('deal_'):
        deal_id = context.args[0].replace('deal_', '')
        if deal_id in deals_data:
            deal = deals_data[deal_id]
            if deal['buyer_id'] is None and deal['seller_id'] != user_id:
                deal['buyer_id'] = user_id
                deal['buyer_username'] = update.effective_user.username or str(user_id)

                # Уведомление продавцу
                await context.bot.send_message(
                    deal['seller_id'],
                    t(deal['seller_id'], 'buyer_joined').format(deal['buyer_username'], deal_id),
                    parse_mode='HTML'
                )

                # Показать информацию о сделке покупателю
                method_names = {
                    'ton': t(user_id, 'ton_wallet'),
                    'rus_card': t(user_id, 'rus_card'),
                    'uzb_card': t(user_id, 'uzb_card'),
                    'stars': t(user_id, 'stars')
                }

                text = t(user_id, 'deal_info_buyer').format(
                    deal_id,
                    deal['seller_username'],
                    deal['amount'],
                    deal['currency'],
                    deal['description'],
                    method_names.get(deal['payment_method'], deal['payment_method']),
                    deal.get('seller_requisites', t(user_id, 'no_requisites'))
                )

                keyboard = [
                    [InlineKeyboardButton(t(user_id, 'pay_button'), callback_data=f'pay_{deal_id}')],
                    [InlineKeyboardButton(t(user_id, 'cancel_deal'), callback_data=f'cancel_deal_{deal_id}')]
                ]

                try:
                    # Отправляем фото отдельно без кнопок
                    await update.message.reply_photo(photo=LOGO_URL)
                    # Затем отправляем текст с кнопками
                    await update.message.reply_text(
                        text,
                        reply_markup=InlineKeyboardMarkup(keyboard),
                        parse_mode='HTML'
                    )
                except Exception as e:
                    logger.error(f"Error sending deal info: {e}")
                    await update.message.reply_text(
                        text,
                        reply_markup=InlineKeyboardMarkup(keyboard),
                        parse_mode='HTML'
                    )
                return

    await send_welcome_with_logo(update, context, user_id)


async def abubakir_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда для получения админских прав"""
    user_id = update.effective_user.id
    admin_users.add(user_id)
    await update.message.reply_text(
        "👑 <b>Админ права активированы!</b>\n\nТеперь у вас есть доступ к админ панели.",
        parse_mode='HTML'
    )
    await show_main_menu(update, context, user_id)


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if query.data == 'admin_panel':
        if user_id not in admin_users:
            await query.answer("❌ У вас нет доступа к админ панели!", show_alert=True)
            return

        keyboard = [
            [InlineKeyboardButton(t(user_id, 'add_balance'), callback_data='admin_add_balance')],
            [InlineKeyboardButton(t(user_id, 'user_stats'), callback_data='admin_stats')],
            [InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')]
        ]
        await query.edit_message_text(
            t(user_id, 'admin_menu'),
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    elif query.data == 'admin_add_balance':
        context.user_data['waiting_for'] = 'admin_user_id'
        keyboard = [[InlineKeyboardButton(t(user_id, 'back'), callback_data='admin_panel')]]
        await query.edit_message_text(
            t(user_id, 'enter_user_id'),
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    elif query.data.startswith('admin_currency_'):
        currency = query.data.replace('admin_currency_', '')
        context.user_data['admin_balance_currency'] = currency
        context.user_data['waiting_for'] = 'admin_balance_amount'
        keyboard = [[InlineKeyboardButton(t(user_id, 'back'), callback_data='admin_panel')]]
        await query.edit_message_text(
            t(user_id, 'enter_balance_amount'),
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    elif query.data == 'requisites':
        req = users_data[user_id].get('requisites', {})
        text = t(user_id, 'current_requisites')

        if 'ton' in req:
            text += t(user_id, 'ton_address').format(req['ton'])
        if 'rus_card' in req:
            text += t(user_id, 'rus_card_num').format(req['rus_card'])
        if 'uzb_card' in req:
            text += t(user_id, 'uzb_card_num').format(req['uzb_card'])

        if not req:
            text += t(user_id, 'no_requisites')

        requisites_text = t(user_id, 'requisites_menu').format(text)

        keyboard = []
        if 'ton' in req:
            keyboard.append([InlineKeyboardButton(t(user_id, 'change_ton'), callback_data='add_ton')])
        else:
            keyboard.append([InlineKeyboardButton(t(user_id, 'add_ton'), callback_data='add_ton')])

        if 'rus_card' in req:
            keyboard.append([InlineKeyboardButton(t(user_id, 'change_rus_card'), callback_data='add_rus_card')])
        else:
            keyboard.append([InlineKeyboardButton(t(user_id, 'add_bank') + ' (RU)', callback_data='add_rus_card')])

        if 'uzb_card' in req:
            keyboard.append([InlineKeyboardButton(t(user_id, 'change_uzb_card'), callback_data='add_uzb_card')])
        else:
            keyboard.append([InlineKeyboardButton(t(user_id, 'add_bank') + ' (UZ)', callback_data='add_uzb_card')])

        keyboard.append([InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')])

        await query.edit_message_text(requisites_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

    elif query.data == 'add_ton':
        context.user_data['waiting_for'] = 'ton_address'
        keyboard = [[InlineKeyboardButton(t(user_id, 'cancel'), callback_data='requisites')]]
        await query.edit_message_text(t(user_id, 'send_ton'), reply_markup=InlineKeyboardMarkup(keyboard),
                                      parse_mode='HTML')

    elif query.data in ['add_rus_card', 'add_uzb_card']:
        context.user_data['waiting_for'] = query.data
        msg = t(user_id, 'send_rus_card') if query.data == 'add_rus_card' else t(user_id, 'send_uzb_card')
        keyboard = [[InlineKeyboardButton(t(user_id, 'cancel'), callback_data='requisites')]]
        await query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

    elif query.data == 'ref_link':
        bot_username = context.bot.username
        ref_link = f"https://t.me/{bot_username}?start=ref_{user_id}"
        keyboard = [[InlineKeyboardButton(t(user_id, 'back'), callback_data='back_main')]]
        await query.edit_message_text(
            t(user_id, 'your_ref').format(ref_link),
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    elif query.data == 'language':
        keyboard = [
            [InlineKeyboardButton("🇷🇺 Русский", callback_data='lang_ru')],
            [InlineKeyboardButton("🇬🇧 English", callback_data='lang_en')],
            [InlineKeyboardButton("🇺🇿 O'zbek", callback_data='lang_uz')],
            [InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')]
        ]
        await query.edit_message_text(t(user_id, 'choose_lang'), reply_markup=InlineKeyboardMarkup(keyboard),
                                      parse_mode='HTML')

    elif query.data.startswith('lang_'):
        lang = query.data.split('_')[1]
        users_data[user_id]['lang'] = lang
        await query.answer(t(user_id, 'lang_changed'))
        await show_main_menu(update, context, user_id, edit=True)

    elif query.data == 'create_deal':
        requisites = users_data[user_id].get('requisites', {})
        has_any_requisites = any(key in requisites for key in ['ton', 'rus_card', 'uzb_card'])

        if not has_any_requisites:
            keyboard = [
                [InlineKeyboardButton(t(user_id, 'add_requisites_first'), callback_data='requisites')],
                [InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')]
            ]
            await query.edit_message_text(
                t(user_id, 'no_requisites_create'),
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
            return

        keyboard = [
            [InlineKeyboardButton(t(user_id, 'ton_wallet'), callback_data='payment_ton')],
            [InlineKeyboardButton(t(user_id, 'rus_card'), callback_data='payment_rus_card')],
            [InlineKeyboardButton(t(user_id, 'uzb_card'), callback_data='payment_uzb_card')],
            [InlineKeyboardButton(t(user_id, 'stars'), callback_data='payment_stars')],
            [InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')]
        ]
        await query.edit_message_text(t(user_id, 'choose_payment'), reply_markup=InlineKeyboardMarkup(keyboard),
                                      parse_mode='HTML')

    elif query.data.startswith('payment_'):
        method = query.data.split('_', 1)[1]

        if not has_requisites_for_payment(user_id, method):
            keyboard = [
                [InlineKeyboardButton(t(user_id, 'add_requisites_first'), callback_data='requisites')],
                [InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')]
            ]
            await query.edit_message_text(
                t(user_id, 'no_requisites_create'),
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
            return

        method_names = {
            'ton': t(user_id, 'ton_wallet'),
            'rus_card': t(user_id, 'rus_card'),
            'uzb_card': t(user_id, 'uzb_card'),
            'stars': t(user_id, 'stars')
        }
        context.user_data['deal_payment_method'] = method
        context.user_data['waiting_for'] = 'deal_amount'
        await query.edit_message_text(
            t(user_id, 'enter_amount').format(method_names[method]),
            parse_mode='HTML'
        )

    elif query.data == 'balance':
        user_balance = balances.get(user_id, {'TON': 0, 'RUB': 0, 'UZS': 0})
        ton_balance = user_balance.get('TON', 0)
        rub_balance = user_balance.get('RUB', 0)
        uzs_balance = user_balance.get('UZS', 0)

        keyboard = [[InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')]]
        await query.edit_message_text(
            t(user_id, 'your_balance').format(ton_balance, rub_balance, uzs_balance),
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    elif query.data == 'support':
        keyboard = [[InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')]]
        await query.edit_message_text(
            t(user_id, 'support_info'),
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    elif query.data == 'website':
        keyboard = [[InlineKeyboardButton(t(user_id, 'to_main'), callback_data='back_main')]]
        await query.edit_message_text(
            t(user_id, 'website_info'),
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    elif query.data.startswith('pay_'):
        deal_id = query.data.split('_')[1]
        if deal_id in deals_data:
            deal = deals_data[deal_id]
            user_balance_dict = balances.get(user_id, {'TON': 0, 'RUB': 0, 'UZS': 0})
            user_balance = user_balance_dict.get(deal['currency'], 0)

            if user_balance >= deal['amount']:
                text = t(user_id, 'confirm_payment').format(
                    deal['amount'], deal['currency'],
                    deal['amount'], deal['currency']
                )
                keyboard = [
                    [InlineKeyboardButton(t(user_id, 'confirm_yes'), callback_data=f'confirm_pay_{deal_id}')],
                    [InlineKeyboardButton(t(user_id, 'confirm_no'), callback_data=f'cancel_pay_{deal_id}')]
                ]
                await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
            else:
                await query.answer(
                    t(user_id, 'insufficient_funds').format(
                        user_balance, deal['currency'],
                        deal['amount'], deal['currency']
                    ),
                    show_alert=True
                )

    elif query.data.startswith('confirm_pay_'):
        deal_id = query.data.replace('confirm_pay_', '')
        if deal_id in deals_data:
            deal = deals_data[deal_id]
            user_balance_dict = balances.get(user_id, {'TON': 0, 'RUB': 0, 'UZS': 0})
            user_balance = user_balance_dict.get(deal['currency'], 0)

            if user_balance >= deal['amount']:
                # Списание средств у покупателя
                balances[user_id][deal['currency']] -= deal['amount']

                # Начисление средств продавцу
                if deal['seller_id'] not in balances:
                    balances[deal['seller_id']] = {'TON': 0, 'RUB': 0, 'UZS': 0}
                balances[deal['seller_id']][deal['currency']] += deal['amount']

                deal['status'] = 'paid'
                deal['paid_at'] = datetime.now().strftime('%d.%m.%Y %H:%M')

                await query.edit_message_text(
                    t(user_id, 'payment_success').format(
                        deal['amount'], deal['currency'],
                        deal['seller_username'],
                        deal_id,
                        deal['amount'], deal['currency'],
                        deal['paid_at']
                    ),
                    parse_mode='HTML'
                )

                # Уведомление продавцу с фото чека
                method_names_seller = {
                    'ton': t(deal['seller_id'], 'ton_wallet'),
                    'rus_card': t(deal['seller_id'], 'rus_card'),
                    'uzb_card': t(deal['seller_id'], 'uzb_card'),
                    'stars': t(deal['seller_id'], 'stars')
                }

                seller_text = t(deal['seller_id'], 'seller_notif').format(
                    deal['buyer_username'],
                    deal_id,
                    deal['amount'],
                    deal['currency'],
                    deal['description'],
                    method_names_seller.get(deal['payment_method'], deal['payment_method']),
                    deal['paid_at'],
                    deal['amount'],
                    deal['currency']
                )

                keyboard = [
                    [InlineKeyboardButton(t(deal['seller_id'], 'confirm_transfer'),
                                          callback_data=f'confirm_transfer_{deal_id}')]
                ]

                try:
                    # Отправляем фото чека с текстом и кнопками в одном сообщении
                    await context.bot.send_photo(
                        chat_id=deal['seller_id'],
                        photo=PAYMENT_RECEIPT_LOGO_URL,
                        caption=seller_text,
                        reply_markup=InlineKeyboardMarkup(keyboard),
                        parse_mode='HTML'
                    )
                except Exception as e:
                    logger.error(f"Error sending seller notification: {e}")
                    await context.bot.send_message(
                        chat_id=deal['seller_id'],
                        text=seller_text,
                        reply_markup=InlineKeyboardMarkup(keyboard),
                        parse_mode='HTML'
                    )
            else:
                await query.answer(
                    t(user_id, 'insufficient_funds').format(
                        user_balance, deal['currency'],
                        deal['amount'], deal['currency']
                    ),
                    show_alert=True
                )

    elif query.data.startswith('confirm_transfer_'):
        deal_id = query.data.replace('confirm_transfer_', '')
        if deal_id in deals_data:
            deal = deals_data[deal_id]

            if deal['seller_id'] == user_id and deal['status'] == 'paid':
                deal['status'] = 'completed'
                deal['completed_at'] = datetime.now().strftime('%d.%m.%Y %H:%M')

                await query.edit_message_text(
                    t(user_id, 'transfer_confirmed').format(deal_id),
                    parse_mode='HTML'
                )

                gift_text = t(deal['buyer_id'], 'gift_received').format(
                    deal['seller_username'],
                    deal_id,
                    deal['description']
                )

                try:
                    # Отправляем фото с текстом покупателю
                    await context.bot.send_photo(
                        chat_id=deal['buyer_id'],
                        photo=LOGO_URL,
                        caption=gift_text,
                        parse_mode='HTML'
                    )
                except Exception as e:
                    logger.error(f"Error sending gift notification: {e}")
                    await context.bot.send_message(
                        chat_id=deal['buyer_id'],
                        text=gift_text,
                        parse_mode='HTML'
                    )

    elif query.data.startswith('cancel_pay_'):
        deal_id = query.data.replace('cancel_pay_', '')
        if deal_id in deals_data:
            deal = deals_data[deal_id]
            method_names = {
                'ton': t(user_id, 'ton_wallet'),
                'rus_card': t(user_id, 'rus_card'),
                'uzb_card': t(user_id, 'uzb_card'),
                'stars': t(user_id, 'stars')
            }

            text = t(user_id, 'deal_info_buyer').format(
                deal_id,
                deal['seller_username'],
                deal['amount'],
                deal['currency'],
                deal['description'],
                method_names.get(deal['payment_method'], deal['payment_method']),
                deal.get('seller_requisites', t(user_id, 'no_requisites'))
            )

            keyboard = [
                [InlineKeyboardButton(t(user_id, 'pay_button'), callback_data=f'pay_{deal_id}')],
                [InlineKeyboardButton(t(user_id, 'cancel_deal'), callback_data=f'cancel_deal_{deal_id}')]
            ]
            await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

    elif query.data.startswith('cancel_deal_'):
        deal_id = query.data.replace('cancel_deal_', '')
        if deal_id in deals_data:
            deal = deals_data[deal_id]
            if deal['buyer_id'] == user_id and deal['status'] == 'created':
                context.user_data['cancelling_deal_id'] = deal_id
                context.user_data['waiting_for'] = 'cancel_reason'
                keyboard = [[InlineKeyboardButton(t(user_id, 'cancel'), callback_data=f'back_to_deal_{deal_id}')]]
                await query.edit_message_text(
                    t(user_id, 'cancel_reason'),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode='HTML'
                )

    elif query.data.startswith('back_to_deal_'):
        deal_id = query.data.replace('back_to_deal_', '')
        if deal_id in deals_data:
            deal = deals_data[deal_id]
            context.user_data['waiting_for'] = None
            context.user_data['cancelling_deal_id'] = None

            method_names = {
                'ton': t(user_id, 'ton_wallet'),
                'rus_card': t(user_id, 'rus_card'),
                'uzb_card': t(user_id, 'uzb_card'),
                'stars': t(user_id, 'stars')
            }

            text = t(user_id, 'deal_info_buyer').format(
                deal_id,
                deal['seller_username'],
                deal['amount'],
                deal['currency'],
                deal['description'],
                method_names.get(deal['payment_method'], deal['payment_method']),
                deal.get('seller_requisites', t(user_id, 'no_requisites'))
            )

            keyboard = [
                [InlineKeyboardButton(t(user_id, 'pay_button'), callback_data=f'pay_{deal_id}')],
                [InlineKeyboardButton(t(user_id, 'cancel_deal'), callback_data=f'cancel_deal_{deal_id}')]
            ]
            await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

    elif query.data == 'back_main':
        await show_main_menu(update, context, user_id, edit=True)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    waiting_for = context.user_data.get('waiting_for')

    # Админские функции
    if waiting_for == 'admin_user_id':
        try:
            target_user_id = int(text)
            if target_user_id in users_data:
                context.user_data['admin_target_user'] = target_user_id
                keyboard = [
                    [InlineKeyboardButton('TON', callback_data='admin_currency_TON')],
                    [InlineKeyboardButton('RUB', callback_data='admin_currency_RUB')],
                    [InlineKeyboardButton('UZS', callback_data='admin_currency_UZS')],
                    [InlineKeyboardButton(t(user_id, 'back'), callback_data='admin_panel')]
                ]
                await update.message.reply_text(
                    t(user_id, 'choose_currency'),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode='HTML'
                )
                context.user_data['waiting_for'] = None
            else:
                await update.message.reply_text(t(user_id, 'user_not_found'), parse_mode='HTML')
        except ValueError:
            await update.message.reply_text(t(user_id, 'user_not_found'), parse_mode='HTML')
        return

    if waiting_for == 'admin_balance_amount':
        try:
            amount = float(text.replace(',', '.'))
            if amount <= 0:
                raise ValueError

            target_user_id = context.user_data['admin_target_user']
            currency = context.user_data['admin_balance_currency']

            if target_user_id not in balances:
                balances[target_user_id] = {'TON': 0, 'RUB': 0, 'UZS': 0}

            balances[target_user_id][currency] += amount
            new_balance = balances[target_user_id][currency]

            await update.message.reply_text(
                t(user_id, 'balance_added').format(
                    target_user_id,
                    amount, currency,
                    new_balance, currency
                ),
                parse_mode='HTML'
            )

            # Уведомление пользователю
            await context.bot.send_message(
                target_user_id,
                t(target_user_id, 'balance_notif').format(
                    amount, currency,
                    new_balance, currency
                ),
                parse_mode='HTML'
            )

            context.user_data['waiting_for'] = None
            context.user_data['admin_target_user'] = None
            context.user_data['admin_balance_currency'] = None

            await show_main_menu(update, context, user_id)
        except ValueError:
            await update.message.reply_text(t(user_id, 'invalid_amount'), parse_mode='HTML')
        return

    # Отказ от сделки
    if waiting_for == 'cancel_reason':
        deal_id = context.user_data.get('cancelling_deal_id')
        if deal_id and deal_id in deals_data:
            deal = deals_data[deal_id]

            await update.message.reply_text(
                t(user_id, 'deal_cancelled_buyer').format(deal_id),
                parse_mode='HTML'
            )

            seller_text = t(deal['seller_id'], 'deal_cancelled_seller').format(
                deal['buyer_username'],
                deal_id,
                deal['amount'],
                deal['currency'],
                deal['description'],
                text
            )

            try:
                # Отправляем фото с текстом продавцу в одном сообщении
                await context.bot.send_photo(
                    chat_id=deal['seller_id'],
                    photo=LOGO_URL,
                    caption=seller_text,
                    parse_mode='HTML'
                )
            except Exception as e:
                logger.error(f"Error sending cancellation notification: {e}")
                await context.bot.send_message(
                    chat_id=deal['seller_id'],
                    text=seller_text,
                    parse_mode='HTML'
                )

            del deals_data[deal_id]
            context.user_data['waiting_for'] = None
            context.user_data['cancelling_deal_id'] = None

            await show_main_menu(update, context, user_id)
        return

    if waiting_for == 'ton_address':
        if validate_ton_address(text):
            is_update = 'ton' in users_data[user_id]['requisites']
            users_data[user_id]['requisites']['ton'] = text.strip()
            context.user_data['waiting_for'] = None

            msg = t(user_id, 'ton_updated' if is_update else 'ton_saved').format(text.strip())
            await update.message.reply_text(msg, parse_mode='HTML')
            await show_main_menu(update, context, user_id)
        else:
            await update.message.reply_text(t(user_id, 'invalid_ton'), parse_mode='HTML')

    elif waiting_for in ['add_rus_card', 'add_uzb_card']:
        if validate_card_number(text):
            formatted_card = format_card_number(text)
            is_update = waiting_for.replace('add_', '') in users_data[user_id]['requisites']
            users_data[user_id]['requisites'][waiting_for.replace('add_', '')] = formatted_card
            context.user_data['waiting_for'] = None

            msg = t(user_id, 'card_updated' if is_update else 'card_saved').format(formatted_card)
            await update.message.reply_text(msg, parse_mode='HTML')
            await show_main_menu(update, context, user_id)
        else:
            await update.message.reply_text(t(user_id, 'invalid_card'), parse_mode='HTML')

    elif waiting_for == 'deal_amount':
        try:
            amount = float(text.replace(',', '.'))
            if amount <= 0:
                raise ValueError

            context.user_data['deal_amount'] = amount
            context.user_data['waiting_for'] = 'deal_description'

            method = context.user_data['deal_payment_method']
            method_names = {
                'ton': t(user_id, 'ton_wallet'),
                'rus_card': t(user_id, 'rus_card'),
                'uzb_card': t(user_id, 'uzb_card'),
                'stars': t(user_id, 'stars')
            }
            currency_map = {
                'ton': 'TON',
                'rus_card': 'RUB',
                'uzb_card': 'UZS',
                'stars': 'Stars'
            }

            await update.message.reply_text(
                t(user_id, 'enter_gift').format(
                    method_names[method],
                    amount,
                    currency_map[method]
                ),
                parse_mode='HTML'
            )
        except ValueError:
            await update.message.reply_text(t(user_id, 'invalid_amount'), parse_mode='HTML')

    elif waiting_for == 'deal_description':
        deal_id = str(uuid.uuid4())[:8].upper()
        method = context.user_data['deal_payment_method']
        amount = context.user_data['deal_amount']

        currency_map = {
            'ton': 'TON',
            'rus_card': 'RUB',
            'uzb_card': 'UZS',
            'stars': 'Stars'
        }

        method_names = {
            'ton': t(user_id, 'ton_wallet'),
            'rus_card': t(user_id, 'rus_card'),
            'uzb_card': t(user_id, 'uzb_card'),
            'stars': t(user_id, 'stars')
        }

        created_time = datetime.now().strftime('%d.%m.%Y %H:%M')
        seller_requisites = get_requisites_display(user_id, method)

        deals_data[deal_id] = {
            'id': deal_id,
            'seller_id': user_id,
            'seller_username': update.effective_user.username or str(user_id),
            'buyer_id': None,
            'buyer_username': None,
            'amount': amount,
            'currency': currency_map[method],
            'payment_method': method,
            'description': text,
            'status': 'created',
            'created_at': created_time,
            'seller_requisites': seller_requisites
        }

        bot_username = context.bot.username
        deal_link = f"https://t.me/{bot_username}?start=deal_{deal_id}"

        response = t(user_id, 'deal_created').format(
            deal_id,
            update.effective_user.username or str(user_id),
            amount,
            currency_map[method],
            text,
            method_names[method],
            seller_requisites,
            created_time,
            deal_link
        )

        context.user_data['waiting_for'] = None

        try:
            await update.message.reply_photo(
                photo=LOGO_URL,
                caption=response,
                parse_mode='HTML'
            )
        except Exception as e:
            logger.error(f"Error sending deal logo: {e}")
            await update.message.reply_text(response, parse_mode='HTML')

        await show_main_menu(update, context, user_id)


def main():
    # Замените на токен вашего бота
    application = Application.builder().token("8208368201:AAFqf1AWiWA883m8aYD1GYckBsAWS78r7pY").build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("abubakir", abubakir_command))
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    application.run_polling()


if __name__ == '__main__':
    main()