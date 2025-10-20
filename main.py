import pandas as pd
import logging
from requests import post
from http import HTTPStatus
from bs4 import BeautifulSoup

MAIN_WEBSITE = 'https://results.chicagomarathon.com/2025/'
ATHLETE_NAME_CLASS = 'list-field type-fullname'
ATHLETE_DIVISION_CLASS = 'list-field type-age_class'
ATHLETE_TIMES_CLASS =  'list-field type-time'
PAGES_CLASS = "hidden-xs hidden-sm"

GENDERS = ['M', 'W']
OUTPUT_CSV = 'output.csv'
OUTPUT_PICKLE = 'output.pkl'

QUERY_PARAMETERS = {
    'page':1,
    'search[sex]':'M',
    'pid':'list',
    'pidp':'start',
    'lang':'EN_CAP',
    'startpage':'start_responsive',
    'startpage_type':'lists',
    'event_main_group':'runner',
    'event':'MAR',
    'search[age_class]':'%',
    'num_results':'1000'
}

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logging.getLogger('urllib3.connectionpool').disabled = True
lg = logging.getLogger(__name__)

def get_marathon_times(in_list, prefix):
    
    list_time_string = [x.replace(prefix, '') for x in in_list if prefix in x]
    list_seconds = [0]*len(list_time_string)

    for (i, val) in enumerate(list_time_string):
        if not ('–' in val):
            parts = val.split(':')
            list_seconds[i] = int(parts[0])*60*60+int(parts[1])*60+int(parts[2])
        else:
            list_seconds[i] = 0

    return list_seconds

def get_last_page_number():

    res = post(MAIN_WEBSITE, data=QUERY_PARAMETERS)

    if res.status_code == HTTPStatus.OK:
        soup = BeautifulSoup(res.text, "html.parser")
        values = [el.get_text(strip=True) for el in soup.find_all(class_=PAGES_CLASS)]
        if values:
            return int(values[-1])


if __name__ == '__main__':

    df = pd.DataFrame()

    # Loop through genders    
    for gender in GENDERS:
        lg.debug(f'Going through gender {gender}')
        # Every gender is a data set with a unique max page number
        last_page_number = get_last_page_number()
        lg.debug(f'The max page number is {last_page_number}')
        for i in range(1, last_page_number+1):
            lg.debug(f'Going through page {i}')
            QUERY_PARAMETERS['page'] = i
            QUERY_PARAMETERS['search[sex]'] = gender
            res = post(MAIN_WEBSITE, data=QUERY_PARAMETERS)

            if res.status_code == HTTPStatus.OK:
                soup = BeautifulSoup(res.text, "html.parser")

                if df.empty:

                    df = pd.DataFrame({
                        'athlete_name': [el.get_text(strip=True) for el in soup.find_all(class_=ATHLETE_NAME_CLASS)],
                        'athlete_division': [el.get_text(strip=True).replace('Division','') for el in soup.find_all(class_=ATHLETE_DIVISION_CLASS)],
                        'athlete_time_first_half': get_marathon_times([el.get_text(strip=True) for el in soup.find_all(class_=ATHLETE_TIMES_CLASS)], 'HALF'),
                        'athlete_time_finish': get_marathon_times([el.get_text(strip=True) for el in soup.find_all(class_=ATHLETE_TIMES_CLASS)], 'Finish'),
                        'athlete_gender': gender
                    })
                
                else:

                    df_append = pd.DataFrame({
                        'athlete_name': [el.get_text(strip=True) for el in soup.find_all(class_=ATHLETE_NAME_CLASS)],
                        'athlete_division': [el.get_text(strip=True).replace('Division','') for el in soup.find_all(class_=ATHLETE_DIVISION_CLASS)],
                        'athlete_time_first_half': get_marathon_times([el.get_text(strip=True) for el in soup.find_all(class_=ATHLETE_TIMES_CLASS)], 'HALF'),
                        'athlete_time_finish': get_marathon_times([el.get_text(strip=True) for el in soup.find_all(class_=ATHLETE_TIMES_CLASS)], 'Finish'),
                        'athlete_gender': gender
                    })

                    df = pd.concat([df, df_append], ignore_index=True)

    # Sort values
    lg.debug('Sorting values by athlete_time_finish')
    sorted_df = df.sort_values(by="athlete_time_finish", ascending=True)
    lg.debug('Saving to CSV file')
    sorted_df.to_csv(OUTPUT_CSV, index=False, sep =',', encoding='utf-8')
    lg.debug('Saving to Pickle file')
    sorted_df.to_pickle(OUTPUT_PICKLE)
    lg.debug('Finish')

