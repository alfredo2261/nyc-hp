import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sn
import enlopy as el
from get_data import get_season
import get_data


def plot_rooms_by_date(data, rooms, dates, data_to_plot, size):
    plt.figure(figsize=(30, 6))
    legend = []
    if type(rooms) == str:
        rooms = [rooms]
    for room in rooms:
        headings = data[room].columns
        if 'Humidity' in data_to_plot:
            plt.scatter(
                data[room].loc[dates[0]:dates[1]].index,
                data[room].loc[dates[0]:dates[1]][headings[0]],
                s=size
            )
            legend.append(room+' Humidity')

        if 'Temperature' in data_to_plot:
            plt.scatter(
                data[room].loc[dates[0]:dates[1]].index,
                data[room].loc[dates[0]:dates[1]][headings[1]],
                s=size
            )
            legend.append(room+' Temperature')
    plt.legend(legend)
    plt.xticks(rotation = 90)


def plot_average_daily_profiles(data_by_day_of_week, room):
    days_of_week = [
        'Mon',
        'Tues',
        'Wed',
        'Thurs',
        'Fri',
        'Sat',
        'Sun'
    ]

    hours = pd.date_range("00:00", "23:59", freq="12min").time

    for i in range(len(hours)):
        hours[i] = str(hours[i])

    plt.figure(figsize=(25, 5))
    for day in data_by_day_of_week:
        plt.plot(hours, day.Temperature)

    plt.legend(days_of_week)
    plt.title(room + " Average Daily Temperature")
    plt.xticks(rotation=90)

    plt.figure(figsize=(25, 5))
    for day in data_by_day_of_week:
        plt.plot(hours, day.Humidity)

    plt.legend(days_of_week)
    plt.title(room + " Average Daily Humidity")
    plt.xticks(rotation=90)


def get_cumulated_array(data, **kwargs):
    cum = data.clip(**kwargs)
    cum = np.cumsum(cum, axis=0)
    d = np.zeros(np.shape(data))
    d[1:] = cum[:-1]
    return d


def plot_aggregate_difference_from_mean(difference_from_mean_df, rooms):
    normalized = difference_from_mean_df.count()
    difference_from_mean_df = difference_from_mean_df / normalized
    plt.bar(rooms, difference_from_mean_df.sum())
    plt.xticks(rotation=55)
    plt.grid(axis='y')
    if difference_from_mean_df.index[-1] < pd.Timestamp('2020-08-07'):
        system = 'Boiler '
    else:
        system = 'Heat pump '

    if difference_from_mean_df.columns[0][0:2] == '3W':
        plt.title(system + 'system average Temperature difference from mean')
    else:
        plt.title(system + 'system average ' + difference_from_mean_df.columns[0] + ' difference from mean')


def plot_daily_difference_from_mean(difference_from_mean_df, rooms, outdoor_data):
    start_date = difference_from_mean_df.index.normalize().unique()[0].strftime('%Y-%m-%d')
    end_date = difference_from_mean_df.index.normalize().unique()[-1].strftime('%Y-%m-%d')
    dates = difference_from_mean_df.index
    data = difference_from_mean_df.T
    data = np.array(data)
    data_shape = np.shape(data)
    cumulated_data = get_cumulated_array(data, min=0)
    cumulated_data_neg = get_cumulated_array(data, max=0)
    outdoor_data = outdoor_data.loc[start_date:end_date]
    outdoor_data = outdoor_data.resample('1440MIN').mean()

    # Re-merge negative and positive data.
    row_mask = (data < 0)
    cumulated_data[row_mask] = cumulated_data_neg[row_mask]
    data_stack = cumulated_data

    fig = plt.figure(figsize=(25, 5))
    ax = plt.subplot(111)

    for i in np.arange(0, data_shape[0]):
        ax.bar(dates, data[i], bottom=data_stack[i])

    ax2 = ax.twinx()
    ax2.plot(outdoor_data['Temperature'], color="black")
    box = ax.get_position()
    ax.set_position([box.x0, box.y0, box.width * 0.8, box.height])

    ax.legend(rooms, loc="upper left", bbox_to_anchor=(0, -0.1))
    plt.title(rooms[0][0:2])


# enter electricity df with columns of interest
# Plot load duration curve
def plot_comparison_LDC(electricity_data, apt, start_date, split_date_1, split_date_2, end_date, x_lim):
    electricity_data = electricity_data['Apt ' + str(apt) + ' Heat Pump [kW]']
    fig = plt.figure()
    ax = plt.subplot(111)

    y_maxes = []
    x, y = el.get_LDC(electricity_data[start_date:split_date_1])
    y_max = np.nanmax(y)
    y_maxes.append(y_max)
    ax.plot(x, y)

    x, y = el.get_LDC(electricity_data[split_date_2:end_date])
    y_max = np.nanmax(y)
    y_maxes.append(y_max)
    ax.plot(x, y)

    ax.set_ylim(0, max(y_maxes) * 1.01)
    ax.set_xlim(0, x_lim)
    ax.set_xlabel('Normalized Duration')
    ax.set_ylabel('Power (kW)')
    plt.legend(['Pre insulation', 'Post insulation'])
    plt.title(apt)


def plot_all_apt_LDC(electricity_data, names, xlim):
    fig = plt.figure()
    ax = plt.subplot(111)
    y_maxes = []
    for name in names:
        x, y = el.get_LDC(electricity_data[name])
        y_max = np.nanmax(y)
        ax.plot(x, y)
        y_maxes.append(y_max)
    ax.set_ylim(0, max(y_maxes) * 1.01)
    ax.set_xlim(0, xlim)
    ax.set_xlabel('Normalized Duration')
    ax.set_ylabel('Power (kW)')
    plt.legend([name[4:6] for name in names])


def plot_average_power_profiles(electricity_data, names):
    fig = plt.figure(figsize=(12, 4))
    ax = plt.subplot(111)
    for name in names:
        mean_data = electricity_data[name].groupby(
            [electricity_data[name].index.hour,
             electricity_data[name].index.minute]
        ).mean()
        ax.plot(mean_data.values)
    plt.ylabel('Power (kW)')
    plt.xlabel('Minute of day')
    box = ax.get_position()
    ax.set_position([box.x0, box.y0, box.width * 0.8, box.height])
    ax.legend(names, loc="upper left", bbox_to_anchor=(0, -0.1))


def peak_histograms(peak_times, outdoor_data):
    hours = []
    days = []
    season_list = []
    outdoor_temp = []
    outdoor_data = outdoor_data.resample('1min').mean().ffill()['Temperature']
    for i in peak_times:
        for time in i:
            hours.append(time.hour)
            days.append(time.dayofweek)
            season_list.append(get_season(time, 2022))
            outdoor_temp.append(outdoor_data[time])

    days_of_week = [
        'Monday',
        'Tuesday',
        'Wednesday',
        'Thursday',
        'Friday',
        'Saturday',
        'Sunday'
    ]

    data_to_plot = [
        hours,
        days,
        season_list,
        outdoor_temp
    ]
    x_labels = [
        'Hour of Day',
        'Day of week',
        'Season',
        'Outdoor Temperature'
    ]

    for idx, data in enumerate(data_to_plot):
        if idx == 3:
            ax = plt.subplot(111)
            n, bins, patches = ax.hist(data, edgecolor='black')
            ticks = [(patch._x0 + patch._x1) / 2 for patch in patches]
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
            plt.xticks(ticks, rotation=90)
            ticks = np.round(ticks)
            ticks = [int(i) for i in ticks]
            ax.set_xticklabels(ticks)
            plt.show()
        elif idx == 0:
            ax = plt.subplot(111)
            n, bins, patches = ax.hist(data, edgecolor='black', bins=24)
            ticks = [(patch._x0 + patch._x1) / 2 for patch in patches]
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
            plt.xticks(ticks, rotation=90)
            ticks = np.round(ticks)
            ticks = [int(i) for i in ticks]
            ax.set_xticklabels(ticks)
            plt.show()
        elif idx == 1:
            ax = plt.subplot(111)
            n, bins, patches = ax.hist(data, bins=7, edgecolor='black')
            ticks = [(patch._x0 + patch._x1) / 2 for patch in patches]
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
            plt.xticks(ticks, rotation=90)
            ax.set_xticklabels(days_of_week)
            plt.show()
        elif idx == 2:
            n_bins = len(np.unique(data))
            ax = plt.subplot(111)
            n, bins, patches = ax.hist(data, edgecolor='black', bins=n_bins)
            ticks = [(patch._x0 + patch._x1) / 2 for patch in patches]
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
            plt.xticks(ticks, rotation=90)
            plt.show()


def peak_histograms_comparison(pre_peak_times, post_peak_times, outdoor_data):
    pre_hours = []
    pre_days = []
    pre_season_list = []
    pre_outdoor_temp = []
    outdoor_data = outdoor_data.resample('1min').mean().ffill()['Temperature']
    for i in pre_peak_times:
        for time in i:
            pre_hours.append(time.hour)
            pre_days.append(time.dayofweek)
            pre_season_list.append(get_data.get_season(time, 2021))
            pre_outdoor_temp.append(outdoor_data[time])

    post_hours = []
    post_days = []
    post_season_list = []
    post_outdoor_temp = []
    for i in post_peak_times:
        for time in i:
            post_hours.append(time.hour)
            post_days.append(time.dayofweek)
            post_season_list.append(get_data.get_season(time, 2022))
            post_outdoor_temp.append(outdoor_data[time])

    days_of_week = [
        'Monday',
        'Tuesday',
        'Wednesday',
        'Thursday',
        'Friday',
        'Saturday',
        'Sunday'
    ]

    pre_data_to_plot = [
        pre_hours,
        pre_days,
        pre_season_list,
        pre_outdoor_temp
    ]

    post_data_to_plot = [
        post_hours,
        post_days,
        post_season_list,
        post_outdoor_temp
    ]

    x_labels = [
        'Hour of Day',
        'Day of week',
        'Season',
        'Outdoor Temperature'
    ]
    for idx, data in enumerate(pre_data_to_plot):
        if idx == 0:
            ax = plt.subplot(111)
            n, bins, patches = ax.hist(data, edgecolor='black', bins=
                                       [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,
                                        17,18,19,20,21,22,23,24]
                                       )
            ticks = [(patch._x0 + patch._x1) / 2 for patch in patches]
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
            plt.xticks(ticks, rotation=90)
            #ticks = np.round(ticks)
            ticks = [int(i) for i in ticks]
            ax.set_xticklabels(ticks)
            ax.hist(post_data_to_plot[idx], edgecolor='black', bins=bins, alpha=0.5)
            plt.legend(['Pre insulation', 'Post insulation'])
            plt.show()
        elif idx == 1:
            ax = plt.subplot(111)
            n, bins, patches = ax.hist(data, bins=7, edgecolor='black')
            ticks = [(patch._x0 + patch._x1) / 2 for patch in patches]
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
            plt.xticks(ticks, rotation=90)
            ax.set_xticklabels(days_of_week)
            ax.hist(post_data_to_plot[idx], edgecolor='black', bins=7, alpha=0.5)
            plt.legend(['Pre insulation', 'Post insulation'])
            plt.show()
        elif idx == 2:
            ax = plt.subplot(111)
            n_bins = len(np.unique(data))
            n, bins, patches = ax.hist(data, edgecolor='black', bins=n_bins)
            ticks = [(patch._x0 + patch._x1) / 2 for patch in patches]
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
            plt.xticks(ticks, rotation=90)
            ax.hist(post_data_to_plot[idx], edgecolor='black', bins=n_bins, alpha=0.5)
            plt.legend(['Pre insulation', 'Post insulation'])
            plt.show()
        elif idx == 3:
            ax = plt.subplot(111)
            n, bins, patches = ax.hist(data, edgecolor='black', bins=20, range=[10, 70])
            ticks = [(patch._x0 + patch._x1) / 2 for patch in patches]
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
            plt.xticks(ticks, rotation=90)
            ticks = np.round(ticks)
            ticks = [int(i) for i in ticks]
            ax.set_xticklabels(ticks)
            ax.hist(post_data_to_plot[idx], edgecolor='black', alpha=0.5, bins=bins)
            plt.legend(['Pre insulation', 'Post insulation'])
            plt.show()


def peak_aggregate_histograms(electricity_data, outdoor_data, names, floor):
    agg_demand = np.sum(electricity_data[names], axis=1)
    agg_demand = agg_demand[agg_demand >= floor]
    hours_agg = []
    days_agg = []
    season_list_agg = []
    outdoor_track_agg = []
    outdoor_data = outdoor_data.resample('1min').mean().ffill()['Temperature']
    for i in agg_demand.index:
        hours_agg.append(i.hour)
        days_agg.append(i.dayofweek)
        season_list_agg.append(get_season(i, 2022))
        outdoor_track_agg.append(outdoor_data[i])

    days_of_week = [
        '',
        'Monday',
        'Tuesday',
        'Wednesday',
        'Thursday',
        'Friday',
        'Saturday',
        'Sunday'
    ]

    data_to_plot = [
        hours_agg,
        days_agg,
        season_list_agg,
        outdoor_track_agg
    ]
    x_labels = [
        'Hour of Day',
        'Day of week',
        'Season',
        'Outdoor Temperature'
    ]

    for idx, data in enumerate(data_to_plot):
        if idx != 1:
            fig = plt.figure()
            ax = plt.subplot(111)
            ax.hist(data)
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')
        else:
            fig = plt.figure()
            ax = plt.subplot(111)
            ax.hist(data, bins=7)
            ax.set_xticklabels(days_of_week)
            plt.xlabel(x_labels[idx])
            plt.ylabel('Frequency')


def plot_outdoor_temp_vs_power(apt, outdoor_power_data):
    scatter_x = []
    scatter_y = []
    legend = []

    time_intervals = {
        'Midnight to 6AM': 'k',
        '6AM to 9AM': 'g',
        '9AM to 12PM': 'r',
        '12PM to 3PM': 'c',
        '3PM to 6PM': 'm',
        '6PM to 9PM': 'y',
        '9PM to Midnight': 'b'
    }

    time_idxs = {
        'Midnight to 6AM': 0,
        '6AM to 9AM': 1,
        '9AM to 12PM': 2,
        '12PM to 3PM': 3,
        '3PM to 6PM': 4,
        '6PM to 9PM': 5,
        '9PM to Midnight': 6
    }

    for time in outdoor_power_data.loc[outdoor_power_data.apt == apt].index:
        scatter_x.append(outdoor_power_data.loc[outdoor_power_data.apt == apt]['outdoor'][time])
        scatter_y.append(outdoor_power_data.loc[outdoor_power_data.apt == apt]['power'][time])
        if time.hour >= 0 and time.hour < 6:
            legend.append(time_idxs[list(time_idxs.keys())[0]])
        elif time.hour >= 6 and time.hour < 9:
            legend.append(time_idxs[list(time_idxs.keys())[1]])
        elif time.hour >= 9 and time.hour < 12:
            legend.append(time_idxs[list(time_idxs.keys())[2]])
        elif time.hour >= 12 and time.hour < 15:
            legend.append(time_idxs[list(time_idxs.keys())[3]])
        elif time.hour >= 15 and time.hour < 18:
            legend.append(time_idxs[list(time_idxs.keys())[4]])
        elif time.hour >= 18 and time.hour < 21:
            legend.append(time_idxs[list(time_idxs.keys())[5]])
        elif time.hour >= 21:
            legend.append(time_idxs[list(time_idxs.keys())[6]])

    scatter_x = np.array(scatter_x)
    scatter_y = np.array(scatter_y)

    fig, ax = plt.subplots()
    for g in np.unique(legend):
        ix = np.where(legend == g)
        ax.scatter(
            scatter_x[ix],
            scatter_y[ix],
            c=time_intervals[list(time_intervals.keys())[g]],
            label=list(time_intervals.keys())[g],
            s=30
        )
    ax.legend()
    plt.title(apt)
    plt.xlabel('Outdoor Temperature (F)')
    plt.ylabel('Power (kW)')
    plt.show()


def plot_mean_power_and_setpoint(electricity_data, apt, setpoints):
    mean_data = electricity_data['Apt ' + str(apt) + ' Heat Pump [kW]'].groupby(
        [electricity_data['Apt ' + str(apt) + ' Heat Pump [kW]'].index.hour,
         electricity_data['Apt ' + str(apt) + ' Heat Pump [kW]'].index.minute]
    ).mean()

    fig = plt.figure(figsize=(15, 5))
    ax = plt.subplot(111)

    ax.plot(mean_data.values)
    plt.grid()

    ax2 = ax.twinx()
    ax2.plot([setpoints[i // 60] for i in range(len(setpoints) * 60)])

    ax.legend(['Mean Power (kW)', 'Setpoint Temp (F)'])
    plt.title(apt)
    ax.set_xlabel('Minute of day')
    ax.set_ylabel('Power (kW)')
    ax2.set_ylabel('Temperature (F)')