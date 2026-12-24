"""Does the person have to file? Reasons of par. 46 Abs. 2 EStG that the tool can see; it never says "you need not file".

Steuerklasse 3 alone is no reason: class 3/5 makes filing mandatory only when both spouses received wages.
"""


def duty(threshold, steuerklasse=None, joint=False, both_wages=False, faktor=False, wage_replacement=0.0, other_income=0.0,
         allowance=False):
    reasons = []
    if wage_replacement > threshold:
        reasons.append(f"wage replacement above {threshold} EUR (No. 1)")
    if other_income > threshold:
        reasons.append(f"other taxable income above {threshold} EUR (No. 1)")
    if steuerklasse == 6:
        reasons.append("wages taxed in Steuerklasse 6, so several employers at the same time (No. 2)")
    if joint and both_wages and steuerklasse in (3, 5):
        reasons.append("both spouses had wages and one of them Steuerklasse 5 (No. 3a)")
    if joint and both_wages and faktor:
        reasons.append("both spouses had wages with Steuerklasse 4 and Faktor (No. 3a)")
    if allowance:
        reasons.append("a Freibetrag in the ELStAM, unless your wages are low (No. 4)")
    return reasons
