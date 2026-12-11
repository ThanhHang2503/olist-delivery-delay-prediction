"""Verify both full pipeline runs and independently recompute the approved-cohort features."""

import csv
import hashlib
import math
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path.cwd().resolve()
input_names = ('data/processed/clean_orders.csv','data/interim/order_item_support.csv',
               'data/interim/zip_reference.csv','results/data_preparation/tables/clean_dataset_manifest.csv')
def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def read(path):
    with Path(path).open(encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)


def main():
    start = {p:digest(p) for p in input_names}
    cmd=[sys.executable,'-B','-X','utf8','-m','src.feature_engineering.build_features']
    artifacts = [Path('data/processed/feature_dataset.csv')] + sorted(Path('results/feature_engineering/tables').glob('*.csv'))
    assert len(artifacts)==11
    published = {path: digest(path) for path in artifacts}
    runs = []
    for _ in range(2):
        with TemporaryDirectory(prefix='.task05-check-', dir=root) as folder:
            output = Path(folder).resolve()
            assert output.parent == root and output.name.startswith('.task05-check-')
            subprocess.run([*cmd, '--output-root', folder], check=True)
            runs.append({path: digest(output / path) for path in artifacts})
    assert runs[0] == runs[1] == published
    assert {path: digest(path) for path in artifacts} == published
    assert start == {p:digest(p) for p in input_names}
    print('PASS SHA-256 for 11 outputs in two runs; approved TASK 04 inputs unchanged',flush=True)

    source={r['order_id']:r for r in read(input_names[0])}
    features=list(read(artifacts[0]))
    geo={r['zip_prefix']:r for r in read(input_names[2])}
    alloc=defaultdict(Counter)
    routes={}
    for r in read(input_names[1]):
        seller = r['seller_id']
        loc=(r['seller_zip_code_prefix'],r['seller_state'])
        assert routes.setdefault(seller,loc)==loc
        alloc[r['order_id']][seller]+=1
    def endpoint(zip,state):
        g=geo.get(zip)
        return None if g is None or g['reference_state']!=state else tuple(map(float,(g['latitude'],g['longitude'])))
    def great_circle(a,b):
        u,v,w,z=map(math.radians,(*a,*b))
        dot=math.sin(u)*math.sin(w)+math.cos(u)*math.cos(w)*math.cos(v-z)
        return 6371.0088*math.acos(max(-1,min(1,dot))) if a!=b else 0.
    names=('purchase_hour','is_weekend_order','seller_customer_distance_km','freight_value','item_count','order_weight_g','order_volume_cm3')
    missing=Counter()
    labels=Counter()
    scopes=Counter()
    distance_data=defaultdict(list)
    difference_data=defaultdict(list)
    for row in features:
        oid=row['order_id']
        ref=source[oid]
        for key in ('order_purchase_timestamp','order_delivered_customer_date','is_delayed',
                    'freight_value','item_count','order_weight_g','order_volume_cm3'):
            assert row[key]==ref[key], key
        timestamp=datetime.fromisoformat(ref['order_purchase_timestamp'])
        assert int(row['purchase_hour'])==timestamp.hour
        assert int(row['is_weekend_order'])==(timestamp.isoweekday() in (6,7))
        labels[int(row['is_delayed'])]+=1
        for name in names:
            missing[name]+=not row[name]
        c=endpoint(ref['customer_zip_code_prefix'],ref['customer_state'])
        sellers=alloc[oid]
        scope='multiple_sellers' if len(sellers)>1 else 'single_seller'
        scopes[(scope,'orders')]+=1
        geo_sellers=[(endpoint(*routes[seller]),count) for seller,count in sellers.items()]
        pairs=[(great_circle(c,b),count) for b,count in geo_sellers if c is not None and b is not None]
        if len(pairs)!=len(sellers) or not pairs:
            assert not row['seller_customer_distance_km']
            scopes[(scope,'partly_usable_pairs' if pairs else 'no_usable_pair')]+=1
            continue
        scopes[(scope,'all_pairs_usable')]+=1
        maximum=max(d for d,_ in pairs)
        mean=statistics.mean([d for d,_ in pairs])
        weighted=sum(d*n for d,n in pairs)/sum(n for _,n in pairs)
        assert abs(float(row['seller_customer_distance_km'])-maximum)<1e-6
        for method,value in (('maximum',maximum),('mean',mean),('item_weighted_mean',weighted)):
            distance_data[(scope,method)].append(value)
        if scope=='multiple_sellers':
            for methods, dd in (
                ('maximum_vs_mean',maximum-mean),('maximum_vs_item_weighted_mean',maximum-weighted),
                ('mean_vs_item_weighted_mean',abs(mean-weighted))):
                difference_data[methods].append(dd)
    assert [r['order_id'] for r in features] == list(source) and len(features)==96470
    assert labels=={0:89936,1:6534}
    assert missing==dict(zip(names,(0,0,1128,0,0,22,16),strict=True))
    for audit in read('results/feature_engineering/tables/multi_seller_audit.csv'):
        if audit['scope'] not in ('single_seller','multiple_sellers'):
            continue
        for field in ('orders','all_pairs_usable','partly_usable_pairs','no_usable_pair'):
            assert int(audit[field])==scopes[(audit['scope'],field)]
    for audit in read('results/feature_engineering/tables/distance_method_comparison.csv'):
        scope=audit['scope']
        if scope=='all' or audit['metric']=='distribution':
            continue
        values=(distance_data[(scope,audit['method'])] if audit['metric']=='distance_km'
                else difference_data[audit['method']])
        assert len(values)==int(audit['valid'])
        assert abs(statistics.median(values)-float(audit['median']))<1e-6
        assert abs(max(values)-float(audit['maximum']))<1e-6
    print('PASS independent CSV checks of every order, metadata, label, time features, item aggregates and complete/missing distance; all three methods cross-checked by spherical law of cosines',flush=True)


if __name__ == "__main__":
    main()
