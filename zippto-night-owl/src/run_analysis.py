from pathlib import Path
import zipfile, json, pandas as pd, numpy as np
from scipy import stats

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/raw/zippto_night_owl_v1.1.zip'
OUT=ROOT/'data/processed'
OUT.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(RAW) as z:
    o=pd.read_csv(z.open('orders.csv'))
    customers=pd.read_csv(z.open('customers.csv'))
    assignments=pd.read_csv(z.open('experiment_assignment.csv'))
    stores=pd.read_csv(z.open('stores.csv'))
    rider=pd.read_csv(z.open('cost_rider_by_hour.csv')).set_index('hour').rider_cost_per_order
    cost=json.loads(z.read('cost_sheet.json'))
raw_count=len(o)
utc=o.created_at.astype(str).str.endswith('Z')
dt=pd.Series(pd.NaT,index=o.index,dtype='datetime64[ns]')
dt.loc[utc]=pd.to_datetime(o.loc[utc,'created_at'],format='%Y-%m-%dT%H:%M:%SZ',utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None).values
dt.loc[~utc]=pd.to_datetime(o.loc[~utc,'created_at'],format='%Y-%m-%d %H:%M:%S').values
o['created_at_ist']=dt
citymap={'bombay':'Mumbai','mumbai':'Mumbai','bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','gurgaon':'Gurugram','gurugram':'Gurugram','hyd':'Hyderabad','hyderabad':'Hyderabad'}
o['city']=o.city.astype(str).str.strip().str.lower().map(citymap)
o['priority']=o.source_system.map({'app':0,'legacy_pos':1})
dedup=o.sort_values(['order_id','priority']).drop_duplicates('order_id',keep='first').copy()
refunds=dedup[(dedup.status=='REFUNDED') & (~dedup.is_test)].copy()
refunds['base_order_id']=refunds.order_id.str.replace(r'-R$','',regex=True)
refund_map=refunds.assign(refund_gmv=refunds.gmv.abs()).groupby('base_order_id').refund_gmv.sum()
d=dedup[(dedup.status=='DELIVERED') & (~dedup.is_test)].copy()
d['refund_gmv']=d.order_id.map(refund_map).fillna(0)
d['hour']=d.created_at_ist.dt.hour
d['hour_band']=np.where(d.hour<4,'Night','Day')
d['week']=d.created_at_ist.dt.to_period('W').astype(str)
d['on_time']=(d.delivered_minutes<=d.promised_minutes).astype(int)
d['net_gmv']=d.gmv-d.refund_gmv
d['net_revenue']=cost['gross_margin_on_goods']*(d.gmv-d.discount)+d.delivery_fee
d['rider_cost']=d.hour.map(rider)
d['packaging_cost']=cost['packaging_cost_per_order']
d['date']=d.created_at_ist.dt.strftime('%Y-%m-%d')
launch=pd.Timestamp('2026-09-28')
since=d[d.created_at_ist>=launch].copy()
dates=pd.date_range(launch,since.created_at_ist.max().normalize(),freq='D')
enabled=stores[stores.night_enabled]
store_nights=pd.MultiIndex.from_product([enabled.store_id,dates],names=['store_id','night_date']).to_frame(index=False)
store_nights=store_nights.merge(stores[['store_id','city']],on='store_id')
store_nights['night_date']=store_nights.night_date.dt.strftime('%Y-%m-%d')
store_nights['store_night_cost_inr']=cost['night_store_cost_per_store_per_night_inr']
total_store_cost=store_nights.store_night_cost_inr.sum()
nnight=(since.hour_band=='Night').sum()
since['store_night_cost_allocated']=np.where(since.hour_band=='Night',total_store_cost/nnight,0)
since['contribution_margin']=since.net_revenue-since.rider_cost-since.packaging_cost-since.store_night_cost_allocated
# Output normalized data and dimension/cost tables.
d['date']=d.created_at_ist.dt.strftime('%Y-%m-%d')
d['experiment_group']=d.customer_id.map(assignments.set_index('customer_id').experiment_group)
d.to_csv(OUT/'cleaned_delivered_orders.csv.gz',index=False,compression='gzip')
since['experiment_group']=since.customer_id.map(assignments.set_index('customer_id').experiment_group)
since.to_csv(OUT/'launch_delivered_orders.csv.gz',index=False,compression='gzip')
store_nights.to_csv(OUT/'store_nights.csv',index=False)
assignments.to_csv(OUT/'experiment_assignment.csv',index=False)
stores.to_csv(OUT/'stores.csv',index=False)
pd.read_csv(zipfile.ZipFile(RAW).open('cost_rider_by_hour.csv')).to_csv(OUT/'cost_rider_by_hour.csv',index=False)
(OUT/'cost_sheet.json').write_text(json.dumps(cost,indent=2))
# Audit exports.
o.assign(created_at_ist=dt,city_clean=o.city.astype(str).str.strip().str.lower().map(citymap)).to_csv(OUT/'raw_orders_for_audit.csv.gz',index=False,compression='gzip')
dedup.to_csv(OUT/'deduplicated_orders.csv.gz',index=False,compression='gzip')
# The 12 answer table.
night=since[since.hour_band=='Night']; day=since[since.hour_band=='Day']
refunds['base_order_id']=refunds.order_id.str.replace(r'-R$','',regex=True)
night_c=night.groupby('customer_id').size()
city_net=since.groupby('city').apply(lambda g:g.gmv.sum()-g.refund_gmv.sum()).sort_values(ascending=False)
assigned_n=assignments.groupby('experiment_group').customer_id.nunique()
night_per_user=night.groupby('experiment_group').size().div(assigned_n)
exp_lift=(night_per_user['free_delivery']/night_per_user['control']-1)*100
answers=[
(1,len(d),"SELECT COUNT(*) FROM cleaned_delivered_orders;"),
(2,"; ".join(f"{k}: INR {v:.2f}" for k,v in city_net.items()),"SELECT city, SUM(gmv)-SUM(refund_gmv) FROM launch_orders GROUP BY city ORDER BY 2 DESC;"),
(3,100*len(night)/len(since),"SELECT 100.0*SUM(hour_band='Night')/COUNT(*) FROM launch_orders;"),
(4,f"Night {night.gmv.mean():.2f}; Day {day.gmv.mean():.2f}","SELECT hour_band, AVG(gmv) FROM launch_orders GROUP BY hour_band;"),
(5,f"Night {100*night.on_time.mean():.2f}%; Day {100*day.on_time.mean():.2f}%","SELECT hour_band, 100.0*AVG(on_time) FROM launch_orders GROUP BY hour_band;"),
(6,f"Night {night.contribution_margin.mean():.2f}; Day {day.contribution_margin.mean():.2f}","See sql/analysis_queries.sql Q6."),
(7,"Worst city: "+(since[(since.hour_band=='Night')].groupby('city').apply(lambda g:(g.net_revenue-g.rider_cost-g.packaging_cost).sum()).sub(store_nights.groupby('city').store_night_cost_inr.sum()).div(night.groupby('city').size()).idxmin()),"See sql/analysis_queries.sql Q7."),
(8,100*night_c.ge(2).mean(),"WITH c AS (SELECT customer_id, COUNT(*) n FROM launch_orders WHERE hour_band='Night' GROUP BY customer_id) SELECT 100.0*AVG(n>=2) FROM c;"),
(9,f"Night {100*night.refund_gmv.sum()/night.gmv.sum():.2f}%; Day {100*day.refund_gmv.sum()/day.gmv.sum():.2f}%","SELECT hour_band,100.0*SUM(refund_gmv)/SUM(gmv) FROM launch_orders GROUP BY hour_band;"),
(10,raw_count-len(dedup),"SELECT (SELECT COUNT(*) FROM raw_orders)-(SELECT COUNT(*) FROM deduplicated_orders);"),
(11,int(utc.sum()),"SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z';"),
(12,f"Free delivery {night_per_user['free_delivery']:.4f}; Control {night_per_user['control']:.4f}; Lift {exp_lift:.2f}%","SELECT experiment_group, night_orders/assigned_users FROM assignment LEFT JOIN launch_orders GROUP BY experiment_group;")
]
pd.DataFrame(answers,columns=['Question','Answer','Query / method']).to_csv(ROOT/'outputs/answer_table.csv',index=False)
# Experiment: intention-to-treat, zero-order assigned users retained.
ass=assignments[['customer_id','experiment_group']].copy()
sse=since.merge(ass,on='customer_id',how='inner',suffixes=('','_assigned'))
sse['pre_fixed_margin']=sse.net_revenue-sse.rider_cost-sse.packaging_cost
user_agg=sse.assign(night_order=(sse.hour_band=='Night').astype(int)).groupby('customer_id').agg(
 all_orders=('order_id','size'),night_orders=('night_order','sum'),margin=('contribution_margin','sum'))
users=ass.merge(user_agg,left_on='customer_id',right_index=True,how='left').fillna({'all_orders':0,'night_orders':0,'margin':0})
rows=[]
for metric,label in [('night_orders','Night orders per assigned user'),('all_orders','All orders per assigned user'),('margin','Contribution margin per assigned user')]:
 a=users[users.experiment_group=='free_delivery'][metric]; b=users[users.experiment_group=='control'][metric]
 delta=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
 rows.append((label,a.mean(),b.mean(),delta,delta-1.96*se,delta+1.96*se,stats.ttest_ind(a,b,equal_var=False).pvalue))
# Customer-level average AOV among ordering customers.
cust_aov=sse.groupby(['customer_id','experiment_group']).gmv.mean().reset_index()
a=cust_aov[cust_aov.experiment_group=='free_delivery'].gmv; b=cust_aov[cust_aov.experiment_group=='control'].gmv
delta=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
rows.append(('Average order value per ordering customer',a.mean(),b.mean(),delta,delta-1.96*se,delta+1.96*se,stats.ttest_ind(a,b,equal_var=False).pvalue))
a=(users[users.experiment_group=='free_delivery'].all_orders>0).astype(int); b=(users[users.experiment_group=='control'].all_orders>0).astype(int)
delta=a.mean()-b.mean(); se=np.sqrt(a.mean()*(1-a.mean())/len(a)+b.mean()*(1-b.mean())/len(b))
rows.append(('Any-order conversion rate',a.mean(),b.mean(),delta,delta-1.96*se,delta+1.96*se,stats.chi2_contingency([[a.sum(),len(a)-a.sum()],[b.sum(),len(b)-b.sum()]]).pvalue))
pd.DataFrame(rows,columns=['Metric','Free delivery','Control','Difference','CI 95% low','CI 95% high','p_value']).to_csv(ROOT/'outputs/experiment_results.csv',index=False)
weekly=sse[sse.hour_band=='Night'].assign(week=lambda x:x.created_at_ist.dt.to_period('W').astype(str)).groupby(['week','experiment_group']).size().unstack(fill_value=0)
weekly=weekly.div(users.groupby('experiment_group').size(),axis=1).reset_index()
weekly.to_csv(ROOT/'outputs/weekly_night_orders_per_assigned_user.csv',index=False)
quality=[
 ('Raw order rows',raw_count,'Source rows before cleaning'),
 ('Duplicate order rows removed',raw_count-len(dedup),'Repeated order_id values; retain one after UTC/IST normalization'),
 ('UTC-stamped raw rows',int(utc.sum()),'created_at values ending in Z; convert to Asia/Kolkata'),
 ('Test rows',int(o.is_test.sum()),'is_test = TRUE; exclude from analysis'),
 ('Raw city labels',o.city.nunique(),'Normalize case/whitespace and map to four canonical cities'),
 ('Refund rows after dedupe',len(refunds),'Separate negative REFUNDED rows; link -R to base order_id'),
 ('Cancelled rows after dedupe',int((dedup.status=='CANCELLED').sum()),'Exclude because only delivered orders are analyzed'),
 ('Clean delivered orders',len(d),'Delivered, deduplicated, non-test rows')
]
pd.DataFrame(quality,columns=['Issue','Count','Detection and treatment']).to_csv(ROOT/'outputs/data_quality_log.csv',index=False)
print({'raw_rows':raw_count,'duplicate_rows_removed':raw_count-len(dedup),'utc_rows':int(utc.sum()),'clean_delivered_orders':len(d),'launch_orders':len(since),'night_share_pct':100*nnight/len(since),'night_cm_per_order':since[since.hour_band=='Night'].contribution_margin.mean(),'day_cm_per_order':since[since.hour_band=='Day'].contribution_margin.mean()})
