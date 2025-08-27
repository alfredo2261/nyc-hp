import pandas as pd
from datetime import datetime
import datetime as dt


# this function allows the user to load data for a specific sheet of the dataset (apartment, outdoor, stratification, etc.)
def load_data_by_sheet(sheet):
    data = pd.read_excel("/Users/alfredorodriguez/Desktop/Fall 2021/Research/BoilerHPComparison/MasterSheetNYCHP_all.xlsx", sheet_name = sheet)
    data = data.dropna(how='all', axis=1)
    return data


# this function separates data by room
def separate_data(data):
    headings = data.columns
    datasets = {}
    count = 0
    rooms = []
    if headings[1][0:2] == '3W':
        "different loop method to select rooms (Every 2 columns)"
        while count < len(headings):
            datasets.update({
                headings[count+1]:
                data[
                [str(headings[count]),
                 str(headings[count+1])
                ]
            ]})
            rooms.append(headings[count+1])
            count += 2
    else:
        "select room data every 4 columns"
        while count < len(headings):
            datasets.update({
                headings[count+1]:
                data[
                [str(headings[count]),
                 str(headings[count+2]),
                 str(headings[count+3])
                ]
            ]})
            rooms.append(headings[count+1])
            count += 4
    return datasets, rooms


# this function does unit conversions on the data for timezone, degrees C to F, and data resampling to 12 minutes
def unit_conversions(data, rooms):
    daylight_savings = {
        '2020-03-08 02:00': '2020-03-08 03:00',
        '2020-11-01 01:00': '2020-11-01 02:00',
        '2021-03-14 02:00': '2021-03-14 03:00',
        '2021-11-07 01:00': '2021-11-07 02:00',
        '2022-03-13 02:00': '2022-03-13 03:00'
    }
    if rooms[0][0:2] != '3W':
        for room in rooms:
            headings = data[room].columns
            # Convert C to F
            data[room][headings[2]] = data[room][headings[2]] * 9 / 5 + 32

            # Convert UTC to EST
            mask_start = list(daylight_savings.keys())[0]
            mask_end = daylight_savings[mask_start]
            masked = (data[room][headings[0]] >= mask_start) & (data[room][headings[0]] < mask_end)
            new_time = data[room].mask(masked)

            for key in list(daylight_savings.keys())[1:]:
                mask_start = key
                mask_end = daylight_savings[key]
                masked = (new_time[headings[0]] >= mask_start) & (new_time[headings[0]] < mask_end)
                new_time = new_time.mask(masked)

            new_time = new_time[[headings[0]]][headings[0]].dropna().apply(lambda x: x.to_pydatetime())
            data[room] = data[room].dropna().loc[data[room][headings[0]].isin(new_time)]
            data[room][headings[0]] = data[room][headings[0]].dt.tz_localize('UTC').dt.tz_convert('US/Eastern')
            data[room][headings[0]] = data[room][headings[0]].apply(lambda x: datetime.replace(x, tzinfo=None))

    for room in rooms:
        headings = data[room].columns
        data[room] = data[room].set_index(headings[0])

    if rooms[0] != 'Weather station':
        for room in rooms:
            data[room] = data[room].resample('12MIN').mean()

    return data


def remove_unoccupied_periods(data, rooms):
    if rooms[0][0:2] == '3W':
        for room in rooms:
            start = '2020-11-25'
            end = '2020-11-29'
            exclusion_dates = pd.date_range(start=start, end=end, freq='12min')
            data[room] = data[room].loc[~data[room].index.isin(exclusion_dates)]
            start = '2021-07-03'
            end = '2021-07-05'
            exclusion_dates = pd.date_range(start=start, end=end, freq='12min')
            data[room] = data[room].loc[~data[room].index.isin(exclusion_dates)]
            start = '2021-07-26'
            end = '2021-08-02'
            exclusion_dates = pd.date_range(start=start, end=end, freq='12min')
            data[room] = data[room].loc[~data[room].index.isin(exclusion_dates)]

    if rooms[0][0:2] == '3E':
        for room in rooms:
            start = '2020-06-01'
            end = '2021-08-01'
            exclusion_dates = pd.date_range(start=start, end=end, freq='12min')
            data[room] = data[room].loc[~data[room].index.isin(exclusion_dates)]
            start = '2021-12-23'
            end = '2022-01-03'
            exclusion_dates = pd.date_range(start=start, end=end, freq='12min')
            data[room] = data[room].loc[~data[room].index.isin(exclusion_dates)]
            start = '2021-02-22'
            end = '2021-02-26'
            exclusion_dates = pd.date_range(start=start, end=end, freq='12min')
            data[room] = data[room].loc[~data[room].index.isin(exclusion_dates)]

    if rooms[0][0:2] == '1W':
        for room in rooms:
            start = '2020-02-09'
            end = '2020-02-12'
            exclusion_dates = pd.date_range(start=start, end=end, freq='12min')
            data[room] = data[room].loc[~data[room].index.isin(exclusion_dates)]

    return data