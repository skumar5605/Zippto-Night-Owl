"""Deterministic, read-only question router over verified aggregates.

Not an LLM. Unknown or ambiguous queries are refused, not guessed.
"""
import re

from .dashboard_metrics import ALL, filter_orders, get_metrics, grouped_metrics

SOURCE="Source: dashboard_data/order_summary.csv and repeat_lookup.csv (verified post-launch aggregate snapshot)."
EXAMPLES=[
    "How many night orders in Mumbai in weeks 9-12?",
    "AOV in Bengaluru for control night orders",
    "What is the worst city for night margin?",
    "Night repeat rate for free delivery",
    "What is the free delivery experiment lift?",
    "Do night users order more during the day?",
    "Forecast night orders for the next four weeks?",
]


def scope(q,cube):
    cities=[str(c) for c in sorted(cube.city.unique())]
    selected=[c for c in cities if c.lower() in q or (c=="Bengaluru" and "bangalore" in q)]
    if len(selected)>1:
        raise ValueError("Choose one city or all cities.")
    city=selected[0] if selected else ALL
    has_day=bool(re.search(r"\b(?:day|daytime)\b",q))
    has_night=bool(re.search(r"\b(?:night|nighttime|midnight)\b",q))
    if has_day and has_night:
        raise ValueError("Choose one hour band or ask for all orders; side-by-side comparison is in Operations.")
    band="night" if has_night else "day" if has_day else ALL
    free=bool(re.search(r"\b(?:free[ -]delivery|treatment)\b",q))
    control=bool(re.search(r"\bcontrol\b",q))
    if free and control:
        raise ValueError("Choose one experiment group or all groups; the full comparison is in Experiment readout.")
    group="free_delivery" if free else "control" if control else ALL
    matches=list(re.finditer(r"\b(?:weeks?|w)\s*(\d{1,2})(?:\s*(?:-|–|to|through)\s*(?:weeks?|w)?\s*(\d{1,2}))?\b",q))
    if len(matches)>1 or re.search(r"\bweeks?\s*\d+\s+and\s+\d+",q):
        raise ValueError("Specify one contiguous week range, for example weeks 9-12.")
    match=matches[0] if matches else None
    weeks=(9,16)
    if match:
        weeks=(int(match[1]),int(match[2] or match[1]))
        if not 9<=weeks[0]<=weeks[1]<=16:
            raise ValueError("Available observed post-launch weeks are 9 through 16.")
    # Reject date requests rather than quietly treating them as all weeks.
    if re.search(r"\b(?:today|yesterday|tomorrow|last week|this week|all 16 weeks|pre-launch|before launch)\b",q):
        raise ValueError("Use observed dataset weeks 9–16; this assistant has no live or pre-launch order filter.")
    if re.search(r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b|\b\d{4}-\d\d-\d\d\b",q):
        raise ValueError("Specify the dataset week or week range instead of calendar dates.")
    return city,band,group,weeks


def answer_question(question,cube,repeats,experiment,bonus):
    q=" ".join(question.lower().strip().split())
    if not q or len(q)>250:
        return "Enter one supported question of up to 250 characters."
    if re.search(r"\b(?:raw|customer ids?|order ids?|rider ids?|email|phone|password|delete|drop|insert|execute|update|api key)\b",q):
        return "I can answer aggregate analytics questions only. I cannot expose individual records or execute commands."
    # Only accept words we can interpret. An unknown city can appear anywhere.
    aliases = {"bangalore": "bengaluru", "gurgaon": "gurugram", "bombay": "mumbai",
               "blr": "bengaluru", "hyd": "hyderabad"}
    q = re.sub(r"\b[a-z]+\b", lambda m: aliases.get(m[0], m[0]), q)
    q = q.replace("free-delivery", "free delivery").replace("free_delivery", "free delivery")
    q = re.sub(r"\bw(?=\d)", "week ", q)
    q = q.replace("next 4 weeks", "next four weeks")
    words = set(re.findall(r"[a-z]+", q))
    known = set("""
        a an the did does can you get compare between after at what is was were are how many show me give tell please calculate find
        in for from to through of across by at with and all both city cities group groups
        night nighttime midnight day daytime week weeks total count number delivered orders
        order volume gross net gmv average value aov repeat rate customers customer on time
        timely delivery refund refunds after contribution margin loss profitability per
        free control treatment experiment lift frequency conversion assigned user users
        worst most negative least profitable forecast predict demand next four do more
        during than non full population since launch percentage percent
    """.split())
    known.update(str(c).lower() for c in cube.city.unique())
    if words - known or any(not ch.isascii() and ch not in "–₹’" for ch in q):
        return "Ask one supported metric. That location or filter is not supported. See the examples."
    # A number outside a parsed range must never be silently ignored.
    remainder = re.sub(r"\bweeks?\s*\d{1,2}(?:\s*(?:-|–|to|through)\s*(?:weeks?\s*)?\d{1,2})?\b", "", q)
    leftover_week = re.search(r"\bweeks?\b", remainder) and not words & {"forecast", "predict"}
    if re.search(r"\d", remainder) or leftover_week:
        return "Specify one contiguous week range, for example weeks 9-12."
    if "free" in words and "free delivery" not in q:
        return "Specify free delivery or control for the experiment group."
    explicit_city=any(str(c).lower() in q for c in cube.city.unique()) or "bangalore" in q
    explicit_week=bool(re.search(r"\b(?:weeks?|w)\s*\d+",q))
    if "forecast" in q or "predict" in q:
        unsupported = {"day", "daytime", "gmv", "aov", "margin", "conversion", "repeat",
                       "refund", "contribution", "lift", "control", "treatment", "free", "time"}
        if explicit_city or explicit_week or words & unsupported:
            return "The verified forecast covers all-city night demand across both experiment groups only."
        f=bonus["forecast"]
        return (f"Forecast from the 22 Nov 2026 dataset cutoff: {f['future'][0]['forecast_orders']:,} night orders per week "
                f"for weeks 17–20 (23 Nov–20 Dec 2026), {f['total_forecast_orders']:,} total. "
                "Selected model: last observed week. This is not a live forecast or a guaranteed prediction. "
                "Source: reports/bonus.json.")
    if ("night user" in q or "night customer" in q) and ("day" in q or "daytime" in q):
        if "treatment" in words or explicit_city or explicit_week or "control" in q or "free delivery" in q:
            return "The verified daytime cohort comparison covers the full assigned population and both periods only."
        b=bonus["behavior"]
        n=next(x for x in b["cohorts"] if x["cohort"]=="night_user")
        c=next(x for x in b["cohorts"] if x["cohort"]=="no_night_order")
        return (f"Across all assigned customers after launch, night users averaged {n['post_day_orders_per_user']:.4f} "
                f"day orders/user; non-night users averaged {c['post_day_orders_per_user']:.4f}. "
                "Nearly identical. This post-launch cohort comparison is descriptive, not causal. Source: reports/bonus.json.")
    if "per user" in q and "orders per user" not in q:
        return "See Experiment readout for supported per-user outcomes."
    if "lift" in words or "conversion" in words or "frequency" in words or re.search(r"orders per (?:assigned )?user", q):
        if words & {"day", "daytime", "gmv", "aov", "margin", "repeat", "refund",
                    "contribution", "loss", "time", "profitability", "value"}:
            return "See Experiment readout for the supported night outcomes and their confidence intervals."
        if explicit_city or explicit_week:
            return "The verified ITT lift is for the full randomized population, not a city or week subgroup."
        if "conversion" in words:
            if "frequency" in words or "orders" in words:
                return "Ask for conversion or frequency separately."
            c = experiment["effects"]["converted"]
            return (f"Night conversion: free delivery {c['treatment']:.2f}% vs control {c['control']:.2f}%. "
                    f"Difference {c['difference']:+.2f} percentage points (95% CI "
                    f"{c['ci_low']:.2f} to {c['ci_high']:.2f}, p={c['p_value']:.3f}). "
                    "Full assigned population. Source: reports/experiment.json.")
        f=experiment["effects"]["night_orders"]
        return (f"Full randomized population: night orders per assigned user (free delivery {f['treatment']:.6f} vs control {f['control']:.6f}) increased {f['relative_lift_pct']:.3f}% "
                f"(95% CI {f['relative_lift_ci_low']:.2f}% to {f['relative_lift_ci_high']:.2f}%). "
                "This is the full-population ITT estimate, not a filtered subgroup effect. Source: reports/experiment.json.")
    if "after refunds" in q and ("margin" in q or "profit" in q):
        return "The dashboard uses the cost sheet's official margin formula. See the separate refund-sensitive scenario in the Day 2 report."
    try:
        city,band,group,weeks=scope(q,cube)
    except ValueError as exc:
        return str(exc)
    context=f"{city} cities" if city==ALL else city
    context+=f" · {band} hour band · {group} group · weeks {weeks[0]}–{weeks[1]}"
    if re.search(r"\b(?:worst|most negative|least profitable)\b",q) and "city" in q:
        if words & {"aov", "gmv", "repeat", "time", "refund", "total", "count"}:
            return "The city ranking supports contribution per order only."
        if city!=ALL:
            return "For worst-city ranking, choose all cities."
        selected=filter_orders(cube,city,band,group,weeks)
        ranked=grouped_metrics(selected,["city"]).dropna(subset=["margin_per_order"]).sort_values("margin_per_order")
        if ranked.empty:
            return "No delivered orders in the selected slice."
        row=ranked.iloc[0]
        return f"{row.city} has the lowest contribution per order: ₹{row.margin_per_order:,.2f}. Scope: {context}. {SOURCE}"
    # Intents use specific terms first; one metric per request.
    intents=[]
    if re.search(r"\b(?:aov|average order value)\b",q): intents.append("aov")
    if "net gmv" in q: intents.append("net_gmv")
    elif "gmv" in q: intents.append("gmv")
    if re.search(r"\b(?:repeat rate|repeat customers?)\b",q): intents.append("repeat_rate_pct")
    if re.search(r"\b(?:on[ -]time|timely delivery)\b",q): intents.append("on_time_pct")
    if "refund rate" in q: intents.append("refund_rate_pct")
    if re.search(r"\b(?:margin|contribution|profitability|loss)\b",q):
        intents.append("margin" if "total" in q else "margin_per_order")
    if re.search(r"\b(?:how many|number of|order count|orders count|delivered orders count)\b",q) and "order" in q:
        intents.append("orders")
    if not intents and re.search(r"\b(?:orders|order volume)\b",q) and re.search(r"\b(?:total|count|volume)\b",q):
        intents.append("orders")
    if len(intents)!=1:
        return "Ask one supported metric: order count, GMV, net GMV, AOV, margin, repeat rate, on-time %, or refund rate. See the examples."
    m=get_metrics(cube,repeats,city,band,group,weeks)
    key=intents[0]; value=m[key]
    names={"orders":"Delivered orders","gmv":"Gross GMV","net_gmv":"Net GMV","aov":"AOV",
           "margin":"Total contribution","margin_per_order":"Contribution per order",
           "repeat_rate_pct":"Repeat rate","on_time_pct":"On-time delivery","refund_rate_pct":"Refund rate"}
    if value is None:
        result="N/A (zero denominator)"
    elif key=="orders":
        result=f"{value:,}"
    elif key.endswith("_pct"):
        result=f"{value:.2f}%"
    else:
        result=f"₹{value:,.2f}"
    return f"{names[key]}: {result}. Scope: {context}. {SOURCE}"
