from scipy import stats
import statsmodels.api as sm
from statsmodels.formula.api import ols


def wilcoxon_test(stats_test_table, alpha):
    output = ['Wilcoxon_test']

    stats_test_table = stats_test_table.sample(frac=0.6)

    if len(stats_test_table) == 0:
        output.append('None')
        return output

    difference = stats.wilcoxon(
        stats_test_table['HP_indoor_temp'] - stats_test_table['Boiler_indoor_temp']
    )

    if difference.pvalue <= alpha:
        output.append(['Difference', difference.pvalue])
        hp_greater = stats.wilcoxon(
            stats_test_table['HP_indoor_temp'] - stats_test_table['Boiler_indoor_temp'],
            alternative='greater'
        )

        if hp_greater.pvalue <= alpha:
            output.append(['HP is warmer', hp_greater.pvalue])
        else:
            output.append(['HP is colder', hp_greater.pvalue])

    else:
        output.append(['No Difference', difference.pvalue])

    return output


def paired_t_test(stats_test_table, alpha):
    output = ['Paired_t_test']

    if len(stats_test_table) == 0:
        output.append('None')
        return output

    difference = stats.ttest_rel(
        stats_test_table['HP_indoor_temp'],
        stats_test_table['Boiler_indoor_temp']
    )
    if difference.pvalue <= alpha:
        output.append('Difference')
        hp_greater = stats.ttest_rel(
            stats_test_table['HP_indoor_temp'],
            stats_test_table['Boiler_indoor_temp'],
            alternative='greater'
        )

        if hp_greater.pvalue <= alpha:
            output.append('HP is warmer')
        else:
            output.append('HP is colder')

    else:
        output.append('No Difference')

    return output