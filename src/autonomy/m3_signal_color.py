"""Shared natural-01 HSV rules; no simulator or evaluator input."""
def classify(hsv,policy,sat,value):
    counts={k:0 for k in policy['hue_bands']}
    for h,s,v in hsv:
        if s<sat or v<value:continue
        for label,(low,high) in policy['hue_bands'].items():
            if (low<=h<=high if low<high else h>=low or h<=high):counts[label]+=1
    supported=[k for k,n in counts.items() if n>=policy['minimum_pixels'] and n/max(1,len(hsv))>=policy['minimum_fraction']]
    return supported[0] if len(supported)==1 else 'UNKNOWN'
