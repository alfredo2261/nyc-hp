import pandas as pd
import numpy as np
from astral import LocationInfo
from astral.sun import sun
from datetime import date, datetime
import enlopy as el


def get_average_profile_of_all_rooms(data, rooms):
    output_h = pd.DataFrame()
    output_t = pd.DataFrame()
    for room in rooms:
        headings = data[room].columns
        output_h = output_h.join(data[room][headings[0]], how = 'outer')
        output_t = output_t.join(data[room][headings[1]], how = 'outer')
    output_h['humidity_mean'] = output_h.mean(axis=1)
    output_t['temperature_mean'] = output_t.mean(axis=1)
    output = pd.concat([output_h['humidity_mean'], output_t['temperature_mean']], axis=1)
    return output


def separate_data_by_heating_season(data, rooms):
    boilers = []
    hps = []
    if type(rooms) == str:
        rooms = [rooms]
    for room in rooms:
        temp_data = data[room].copy()
        boiler = temp_data.loc['2019-12-20':'2020-07-01']
        hp = temp_data.loc['2020-08-07':]
        boilers.append(boiler)
        hps.append(hp)
    return boilers, hps


def separate_data_by_day_of_week(data, rooms, start_date, end_date):
    output = []
    room_count = 0
    if type(rooms) == str:
        rooms = [rooms]
    for room in rooms:
        output.append([[] for _ in range(7)])
        temp_data = data[room].loc[start_date:end_date].copy()
        for day in range(7):
            for idx in temp_data.index:
                if datetime.weekday(idx) == day:
                    output[room_count][day].append(data[room].loc[idx])
        room_count += 1
    return output


def get_data_by_day_of_week(room_weekly_data):
    output = [[] for _ in range(7)]
    minutes = [0, 12, 24, 36, 48]
    for idx, day in enumerate(room_weekly_data):
        for hour in range(24):
            for minute in minutes:
                total_h = 0
                total_t = 0
                count = 0
                for item in day:
                    if item.name.hour == hour:
                        if item.name.minute == minute:
                            if not np.isnan(item[item.index[0]]) and not np.isnan(item[item.index[1]]):
                                total_h += item[item.index[0]]
                                total_t += item[item.index[1]]
                                count += 1
                avg_h = total_h / count
                avg_t = total_t / count
                output[idx].append([avg_h, avg_t])

    for i in range(len(output)):
        output[i] = pd.DataFrame(output[i])
        output[i].columns = ['Humidity', 'Temperature']

    return output


def get_average_daily_data(data, rooms, start_date, end_date):
    output = pd.DataFrame()
    for room in rooms:
        temp_data = data[room].loc[start_date:end_date].copy()
        headings = temp_data.columns
        temp_data = temp_data.resample('D').mean()
        temp_data.index.names = ['time']
        if room[0:2] != '3W':
            output = pd.concat([
                output,
                pd.DataFrame({
                    headings[0]: temp_data[headings[0]],
                    headings[1]: temp_data[headings[1]]
                }
                )
            ], axis=1)

        else:
            output = pd.concat([
                output,
                pd.DataFrame({
                    headings[0]: temp_data[headings[0]]
                }
                )
            ], axis=1)
    headings = output.columns
    if rooms[0][0:2] != '3W':
        humidity = output[[heading for heading in headings[::2]]]
        temperature = output[[heading for heading in headings[1::2]]]
        return humidity, temperature, rooms
    else:
        return output, rooms


def get_difference_from_mean_df(average_daily_data):
    global_means = np.mean(average_daily_data, axis=1)
    differences = average_daily_data.sub(global_means, axis=0)
    return differences


def get_apt_hp_electricity_data(data, apt):
    headings = data.columns
    headings = [col for col in headings if apt in col]
    #data = data.set_index('time')
    data = data[headings]
    #data = data.iloc[::-1]
    return data


def generate_sunrise_and_sunset_times(list_of_dates):
    rise_set = []
    city = LocationInfo("New York", "New York", "US/Eastern", 40.799919, -73.968307)
    for day in list_of_dates:
        s = sun(city.observer, date=day, tzinfo='US/Eastern')
        rise_set.append([
            s['sunrise'],
            s['sunset']
        ])
    return rise_set


# input unit converted outdoor data
def lag_outdoor_temp(outdoor_data, timesteps):
    output = pd.DataFrame()
    outdoor_temp_cols = ['Outdoor_temperature_t_' + str(i) for i in range(timesteps + 1)]
    outdoor_humid_cols = ['Outdoor_humidity_t_' + str(i) for i in range(timesteps + 1)]

    if timesteps != 0:
        for i in range(timesteps + 1):
            output = pd.concat([
                output,
                outdoor_data[timesteps - i:len(outdoor_data) - i].reset_index(drop=True).rename(columns={
                    'Humidity': outdoor_humid_cols[i],
                    'Temperature': outdoor_temp_cols[i]
                })
            ],
                axis=1)

    elif timesteps == 0:
        return outdoor_data.rename(columns={
            'Humidity': outdoor_humid_cols[0],
            'Temperature': outdoor_temp_cols[0]
        })

    output = output.set_index(outdoor_data.index[timesteps:len(outdoor_data)])

    return output


# input unit converted outdoor data
def create_summary_tables(trh_data, rooms, outdoor_data, timesteps):
    output = pd.DataFrame(columns=[
        'Indoor_humidity',
        'Indoor_temperature',
        'Heating_system',
        'Day_night',
        'Season',
        'Room',
        'Heating_on_off'
    ])

    outdoor_data = outdoor_data.resample('H').mean()

    #remove this if not only observing electrification dates
    outdoor_data = outdoor_data[:'2022-02-04']

    lag_outdoor = lag_outdoor_temp(outdoor_data, timesteps)

    #elec_data = get_apt_hp_electricity_data(elec_data, rooms[0][0:2])
    #elec_data = elec_data.resample('1H').mean()
    #elec_data = elec_data[:'2022-02-04']
    #elec_data = elec_data[:'2022-05-31']

    #unique_days = np.unique(outdoor_data.index.date)

    #rise_set = generate_sunrise_and_sunset_times(unique_days)

    for room in rooms:
        trh_data[room] = trh_data[room].resample('H').mean()
        system = []  # done
        day_night = []  # done
        on_off = []
        season = []  # done
        #temp_data = trh_data[room]['2019-12-19 19:00':'2022-05-31']
        temp_data = trh_data[room]['2019-12-19 19:00':'2022-02-04']
        lag_temp = lag_outdoor[trh_data[room].index[0]:]
        headings = temp_data.columns

        # Get Heating System and Season
        for timestep in temp_data.index:
            if timestep < pd.Timestamp('2020-08-07'):
                # system.append('Boiler')
                system.append(0)
                if timestep.hour >= 5 and timestep.hour <= 22:
                    on_off.append(1)
                else:
                    on_off.append(0)

            elif timestep >= pd.Timestamp('2020-08-07'):
                system.append(1)
                on_off.append(1)

            if timestep >= pd.Timestamp('2019-10-01') and timestep < pd.Timestamp('2020-04-15'):
                # season.append('Heating')
                season.append(1)
            elif timestep >= pd.Timestamp('2020-04-15') and timestep < pd.Timestamp('2020-10-01'):
                season.append(0)
            elif timestep >= pd.Timestamp('2020-10-01') and timestep < pd.Timestamp('2021-04-15'):
                season.append(1)
            elif timestep >= pd.Timestamp('2021-04-15') and timestep < pd.Timestamp('2021-10-01'):
                season.append(0)
            elif timestep >= pd.Timestamp('2021-10-01') and timestep < pd.Timestamp('2022-04-15'):
                season.append(1)
            elif timestep >= pd.Timestamp('2022-04-15') and timestep < pd.Timestamp('2022-10-01'):
                season.append(0)

            # for idx, day in enumerate(unique_days):
            #     if timestep == day:
            #         if pd.Timestamp(timestep, tz='US/Eastern') >= pd.Timestamp(rise_set[idx][0]) and pd.Timestamp(
            #                 timestep, tz='US/Eastern') < pd.Timestamp(rise_set[idx][1]):
            #             # day_night.append('Day')
            #             day_night.append(1)
            #         else:
            #             day_night.append(0)

            if room[0:2] != "5W":
                if timestep.hour >= 6 and timestep.hour <= 22:
                    day_night.append(1)
                else:
                    day_night.append(0)
            else:
                if timestep.weekday() < 5:
                    if timestep.hour >= 8 and timestep.hour <= 18:
                        day_night.append(0)
                    elif timestep.hour >= 0 and timestep.hour <= 6:
                        day_night.append(0)
                    else:
                        day_night.append(1)
                else:
                    if timestep.hour >= 6 and timestep.hour <= 22:
                        day_night.append(1)
                    else:
                        day_night.append(0)

        # start = 0
        # temp_count = 0
        # timesteps = temp_data.index
        # run = True
        #
        # if timesteps[0] <= boiler_data['time'].values[-1]:
        #     while run:
        #         if timesteps[0] >= boiler_data['time'][start] and timesteps[0] < boiler_data['time'][start + 1]:
        #             run = False
        #         else:
        #             start += 1

        # boiler_dates = boiler_data['time'][start:]
        # while start < len(boiler_data['time']) - 1:
        #     if pd.Timestamp(timesteps[temp_count]) >= boiler_data['time'][start] and pd.Timestamp(
        #             timesteps[temp_count]) < boiler_data['time'][start + 1]:
        #         on_off.append(boiler_data['Motor State'][start])
        #         temp_count += 1
        #     elif pd.Timestamp(timesteps[temp_count]) > boiler_data['time'][start] and pd.Timestamp(
        #             timesteps[temp_count]) > boiler_data['time'][start + 1]:
        #         start += 1
        #     elif pd.Timestamp(timesteps[temp_count]) < boiler_data['time'][start] and pd.Timestamp(
        #             timesteps[temp_count]) < boiler_data['time'][start + 1]:
        #         temp_count += 1
        #     elif pd.Timestamp(timesteps[temp_count]) == boiler_data['time'][start + 1]:
        #         start += 1
        #
        # length = len(on_off)
        # hp_dates = elec_data.index
        # diff = hp_dates[0] - timesteps[length]
        # diff = diff.days * 24 + diff.seconds // 3600
        #
        # for i in range(diff):
        #     on_off.append('None')
        #
        # leftover = len(timesteps) - len(on_off)
        #
        # for i in range(leftover):
        #     data = elec_data["Apt " + str(rooms[0][0:2]) + " Heat Pump [kW]"][i]
        #     if data > 0.01:
        #         on_off.append(1)
        #     elif data <= 0.01:
        #         on_off.append(0)
        #     else:
        #         on_off.append(0)



        temp_data['Heating_system'] = system
        temp_data['Day_night'] = day_night
        temp_data['Season'] = season
        temp_data['Room'] = [room] * len(temp_data)
        temp_data['Heating_on_off'] = on_off
        temp_data.index.names = ['time']

        if str(rooms[0][0:2]) != '3W':
            temp_data = temp_data.rename(columns={
                headings[0]: 'Indoor_humidity',
                headings[1]: 'Indoor_temperature'
            })

        elif str(rooms[0][0:2]) == '3W':
            temp_data = temp_data.rename(columns={
                headings[0]: 'Indoor_temperature'
            })

        temp_data = pd.concat([temp_data, lag_temp], axis=1)
        output = pd.concat([output, temp_data])

    if str(rooms[0][0:2]) == '3W':
        output = output.drop('Indoor_humidity', axis=1)

    return output


def stats_test_table(summary_data, room, day_night, season, tolerance):
    output = pd.DataFrame(columns=[
        'Boiler_indoor_temp',
        'HP_indoor_temp',
        'Boiler_time',
        'HP_time'
    ])

    if room != 'all':
        summary_data = summary_data.loc[summary_data['Room'] == room]

    if day_night != 'all':
        summary_data = summary_data.loc[summary_data['Day_night'] == day_night]

    if season != 'all':
        summary_data = summary_data.loc[summary_data['Season'] == season]

    summary_data = summary_data.dropna()

    summary_boiler = summary_data.loc[summary_data['Heating_system'] == 0]
    summary_boiler = summary_boiler.loc[summary_boiler['Heating_on_off'] == 1]
    summary_boiler = summary_boiler.sort_values(by=['Outdoor_temperature_t_0'])

    summary_hp = summary_data.loc[summary_data['Heating_system'] == 1]
    summary_hp = summary_hp.sort_values(by=['Outdoor_temperature_t_0'])
    summary_hp = summary_hp.loc[summary_hp['Heating_on_off'] == 1]

    boiler_len = len(summary_boiler)
    hp_len = len(summary_hp)

    if boiler_len == 0 or hp_len == 0:
        return output

    if boiler_len < hp_len:
        small_df = summary_boiler.copy()
        large_df = summary_hp.copy()
    else:
        small_df = summary_hp.copy()
        large_df = summary_boiler.copy()

    if small_df['Heating_system'][0] == 0:
        small_tag = 'Boiler_indoor_temp'
        large_tag = 'HP_indoor_temp'
        small_time = 'Boiler_time'
        large_time = 'HP_time'
    else:
        small_tag = 'HP_indoor_temp'
        large_tag = 'Boiler_indoor_temp'
        small_time = 'HP_time'
        large_time = 'Boiler_time'

    headings = small_df.columns[8::2]
    small_count = 0
    large_count = 0
    large_df_temp = large_df.copy()
    while small_count < len(small_df):
        small_slider = [small_df[heading][small_count] for heading in headings]
        large_slider = [large_df_temp[heading][large_count] for heading in headings]
        differences = np.sum([abs(small_slider[i] - large_slider[i]) for i in range(len(small_slider))])
        if differences <= tolerance:
            output = pd.concat([
                output,
                pd.DataFrame({
                    small_tag: [small_df['Indoor_temperature'][small_count]],
                    large_tag: [large_df_temp['Indoor_temperature'][large_count]],
                    small_time: [small_df.index[small_count]],
                    large_time: [large_df_temp.index[large_count]]
                })
            ])
            large_df_temp = large_df_temp.drop(labels=large_df_temp.index[large_count], axis=0)
            small_count += 1
            large_count = 0
        else:
            large_count += 1
        if large_count >= len(large_df_temp):
            small_count += 1
            large_count = 0

    return output


# Relative to the rest of the apartment, has there been a temperature increase or decrease associated with
# the change from boiler to HP in this particular room?
def boiler_and_hp_difference_of_difference(data, rooms, stats_test_table):
    output_boiler = []
    output_hp = []
    for idx, apt in enumerate(rooms):
        temp_data = data[apt]
        output_boiler.append([])
        output_hp.append([])
        for i in range(len(stats_test_table)):
            if str(pd.Timestamp(stats_test_table['Boiler_time'].values[i]).date()) in temp_data.index and str(
                    pd.Timestamp(stats_test_table['HP_time'].values[i]).date()) in temp_data.index:
                boiler_mean = \
                np.mean(temp_data.loc[str(pd.Timestamp(stats_test_table['Boiler_time'].values[i]).date())])[1]
                hp_mean = np.mean(temp_data.loc[str(pd.Timestamp(stats_test_table['HP_time'].values[i]).date())])[1]
                output_boiler[idx].append(boiler_mean)
                output_hp[idx].append(hp_mean)
            else:
                output_boiler[idx].append(np.nan)
                output_hp[idx].append(np.nan)

    boiler_apt_avg = np.mean(pd.DataFrame(output_boiler).T, axis=1)
    hp_apt_avg = np.mean(pd.DataFrame(output_hp).T, axis=1)

    boiler_differences = stats_test_table['Boiler_indoor_temp'].reset_index(drop=True) - boiler_apt_avg
    hp_differences = stats_test_table['HP_indoor_temp'].reset_index(drop=True) - hp_apt_avg

    difference_of_difference = boiler_differences - hp_differences

    return difference_of_difference


def average_max_min_12min_temp(data):
    mean_data = data.groupby([data.index.hour, data.index.minute])[data.columns[1]].mean()
    max_data = data.groupby([data.index.hour, data.index.minute])[data.columns[1]].max()
    min_data = data.groupby([data.index.hour, data.index.minute])[data.columns[1]].min()
    return mean_data, max_data, min_data


def get_electricity_columns(electricity_data, measurement):
    if measurement == 'kW':
        names = list(electricity_data.columns[1::3].values)
    elif measurement == 'Current':
        names = list(electricity_data.columns[0::3].values)
    elif measurement == 'kVA':
        names = list(electricity_data.columns[2::3].values)
    return names


def get_peak_times_per_apt(electricity_data, names, floor):
    kw_data = electricity_data[names]
    kw_data = kw_data.ge(floor)
    kw_data = kw_data[kw_data.any(axis=1)]
    output = []
    for name in names:
        output.append(kw_data.index[kw_data[name] == True].tolist())
    return output


def get_season(now, year):
    Y = year # dummy leap year to allow input X-02-29 (leap day)
    seasons = [('Winter', (date(Y,  1,  1),  date(Y,  3, 20))),
           ('Spring', (date(Y,  3, 21),  date(Y,  6, 20))),
           ('Summer', (date(Y,  6, 21),  date(Y,  9, 22))),
           ('Autumn', (date(Y,  9, 23),  date(Y, 12, 20))),
           ('Winter', (date(Y, 12, 21),  date(Y, 12, 31)))]
    if isinstance(now, datetime):
        now = now.date()
    now = now.replace(year=Y)
    return next(season for season, (start, end) in seasons
                if start <= now <= end)


def get_outdoor_power_data(peak_times, outdoor_data, electricity_data, names):
    outdoor_track = []
    power_track = []
    time_track = []
    apt_track = []
    outdoor_data = outdoor_data.resample('1min').mean().ffill()['Temperature']
    for idx, val in enumerate(peak_times):
        for j in val:
            outdoor_track.append(outdoor_data[j])
            power_track.append(electricity_data[electricity_data.columns[idx]][j])
            time_track.append(j)
            apt_track.append(names[idx][4:6])
    outdoor_power_data = pd.DataFrame({
        'time':time_track,
        'outdoor':outdoor_track,
        'power':power_track,
        'apt':apt_track
    })
    outdoor_power_data = outdoor_power_data.set_index('time', drop=True)
    return outdoor_power_data


def get_LDC_difference(electricity_data, start_date, split_date_1, split_date_2, end_date):
    pre_x, pre_y = el.get_LDC(electricity_data[start_date:split_date_1])
    post_x, post_y = el.get_LDC(electricity_data[split_date_2:end_date])
    return pre_y - post_y