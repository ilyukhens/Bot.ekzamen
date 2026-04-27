import pandas as pd
import numpy as np
import asyncio
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler,MessageHandler,filters,ContextTypes
import os
from dotenv import load_dotenv
from data_set import zhk_list



#  логика ценообразования
def calculjator_price(area, zhk, floor, panorama, view, renovation):
     # Базовые цены ЖК
    zhk_price = {
        'Прототип': 35000,
        'Новый Мир': 40000,
        'Барин': 50000,
        'ZeroTwo': 60000,
        'Огни': 70000
    }

    # 1. Базовая стоимость
    baza_price_per_m2 = zhk_price.get(zhk, 50000)
    baza_total = area * baza_price_per_m2

    # 2. Надбавка за этаж
    cena_floor = 0
    if floor <=5:
        cena_floor +=0
    elif 5<floor<15:
        cena_floor+=2000
    elif 15<floor<=25:
        cena_floor+=4000
    elif 25<floor<=35:
        cena_floor+=6000
    elif 35<floor<=45:
        cena_floor+=8000
    elif 45<floor<=50:
        cena_floor+=10000

    # Надбавка за панорманое окно и вид из окна
    cena_panorama = 5000 if panorama else 0
    cena_view = 5000 if view == 'Лес' else 0

    # 4. Надбавка за ремонт
    cena_renovation = 0
    if renovation == 'Бабушкин':
        cena_renovation = 5000
    elif renovation == 'Евро':
        cena_renovation = 15000

    # Итог
    total_cena = cena_floor + cena_renovation + cena_panorama + cena_view
    final_cena = baza_total +  total_cena
    price_per_m2 = final_cena / area

    return {
        'baza_total': baza_total,
        'cena_floor': cena_floor,
        'cena_panorama': cena_panorama,
        'cena_renovation': cena_renovation,
        'cena_view': cena_view,
        'total_cena': total_cena,
        'final_cena': final_cena,
        'price_per_m2' : price_per_m2
    }

# Обработчики команд бота
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    #Обработчик команды /start
    privetstvie = '''Доброво времени суток! Я персональный бот по расчёту стоимости квартиры вашей мечты!

    Я помогу рассчитать стоимость квартиры с учётом:
    Площади
    Жилого комплекса
    Этажа
    Панорамных окон
    Вида из окна
    Ремонта

Для начала расчёта используйте /calculate'''

    await update.message.reply_text(privetstvie, parse_mode='Markdown')

async def colculjator(update: Update, context: ContextTypes.DEFAULT_TYPE):
    
    # Начала расчёта
    text = '''
    Введите параметры квартиры : 

    Пожалуйста, введите данные в формате:
    Площадь ЖК Этаж Панорама Вид Ремонт

    Пример:
    70 ZeroTwo 20 Да Лес Евро

    Параметры :
    Площадь : число (м²)
    ЖК : Прототип, НовыйМир, Барин, ZeroTwo, Огни
    Этаж : число от 1 до 50
    Панорама : Да/Нет
    Вид : Двор, Улица, Лес
    Ремонт : Нет, Бабушкин, Евро'''

    
    await update.message.reply_text(text, parse_mode='Markdown')

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Обработка ввода данных
    try:
        user_input = update.message.text

        parts =  user_input.split()
        if len(parts) != 6:
            await update.message.reply_text("Неверный формат. Нужно 6 параметров.\nПример: `70 ZeroTwo 20 Да Лес Евро`", parse_mode='Markdown')
            return
        area = float(parts[0])
        zhk = parts[1]
        floor = int(parts[2])
        panorama = parts[3].lower() == 'Да'
        view = parts[4]
        renovation = parts[5]

        # Проверяем корректность данных
        if area <= 0 or area > 500:
            await update.message.reply_text("Площадь должна быть от 1 до 500 м2")
            return
        
        if floor <= 1 or floor > 50:
            await update.message.reply_text("Этаж должен быть от 1 до 50 ")
            return
        
        # Рассчитываем
        result = calculjator_price(area,zhk,floor,panorama,view,renovation)


        # Форматируем результат
        form_result = f"""
        Параметры квартиры : 
        Площадь : {area} м2
        ЖК : {zhk}
        Этаж : {floor}
        Панорама : {'Да' if panorama else 'Нет'}
        Вид : {view}
        Ремонт : {renovation}

        Расчёт стоимости :

        Базовая стоимость : {result['baza_total']:.0f} руб.
        Надбавка за этаж : + {result['cena_floor']:.0f} руб.
        Панорамные окна : + {result['cena_panorama']:.0f} руб.
        Вид из окна : + {result['cena_view']:.0f} руб.
        Ремонт : + {result['cena_renovation']:.0f} руб.

        Всего надбавок : +{result['total_cena']:.0f} руб.

        Итоговая стоимость :

        {result['final_cena']:.0f} руб.

        Цена за м2 : {result['price_per_m2']:,.0f}руб/м2
        Рекомендация : Эта цена является ориентировочной.
        Для точного расчёта обратитесь к менеджеру.
        """.replace(',',' ')

        await update.message.reply_text(form_result, parse_mode='Markdown' )

        # Сохраняем расчёт в историю
        if 'histori' not in context.user_data:
            context.user_data['histori'] = []
        context.user_data['histori'].append({
            'params' : user_input,
            'price' : result['final_cena']
        })
    except ValueError as e:
        await update.message.reply_text(f"Ошибка в данных: {str(e)}\nПроверьте правильность ввода.")
    except Exception as e:
        await update.message.reply_text(f"Произошла ошибка: {str(e)}")

async def histori(update: Update, context: ContextTypes.DEFAULT_TYPE):

    # Показать историю
    if 'histori' not in context.user_data or not context.user_data['histori']:
        await update.message.reply_text("История расчётов пуста.")
        return
    
    histori_text = "История ваших расчётов : \n\n" 
    for i, item in enumerate(context.user_data['histori'][-10:],1):
        histori_text += f"{i}. {item['params']}\n {item['price']:,.0f}руб\n\n".replace(',', ' ')
    
    await update.message.reply_text(histori_text, parse_mode='Markdown' )

# Помощь клиенту 
async def help(update: Update, context: ContextTypes.DEFAULT_TYPE):

    help_text = """
    
    Доступные команды :
    
    /start - Начать работу с ботом
    /calculate - Рассчитать стоимость квартиры
    /history - Показать историю расчётов
    /help - Показать эту справку

    Формат ввода для расчёта :
    Площадь ЖК Этаж Панорама Вид Ремонт

    Пример: 70 ZeroTwo 25 Да Лес Евро

    Доступные ЖК :
    Прототип (35к/м2)
    НовыйМир (40к/м2)
    Барин (50к/м2)
    ZeroTwo (60к/м2)
    Огни (70к/м2)
    """
    await update.message.reply_text(help_text, parse_mode='Markdown')



# Запуск бота
def main():
    """load_dotenv()
    TOKEN = os.getenv('BOT_TOKEN')

    if not TOKEN:
        print("ОШИБКА: Токен не найден!")
        print("Убедись, что в файле .env есть строка: BOT_TOKEN=твой_токен_здесь")
        exit(1)"""
    
    TOKEN = ''
    # Создаём приложение
    app = Application.builder().token(TOKEN).build()

    # Регистрируем обработчики
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('calculate', colculjator))
    app.add_handler(CommandHandler('histori', histori))
    app.add_handler(CommandHandler('help', help))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("БОТ ЗАПУСКАЕТСЯ")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
