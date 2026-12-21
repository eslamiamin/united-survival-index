"""Refresh USI season data; reject conflicts and preserve existing results."""
from pathlib import Path
from urllib.request import urlopen, Request
from io import BytesIO
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
COLS = ['Date','HomeTeam','AwayTeam','FTHG','FTAG']
KEY = ['HomeTeam','AwayTeam']
BASE = 'https://www.football-data.co.uk/'
def download(path):
    with urlopen(Request(BASE+path, headers={'User-Agent':'USI research project'}), timeout=45) as r:
        payload = r.read()
    return parse_csv(payload, path)

def parse_csv(payload, path):
    try:
        raw = pd.read_csv(BytesIO(payload), encoding='utf-8-sig')
    except UnicodeDecodeError:
        raw = pd.read_csv(BytesIO(payload), encoding='cp1252')
    raw.columns = [str(c).replace('ï»¿', '').replace('\ufeff', '').strip() for c in raw.columns]
    required = {'Div', 'Date', 'HomeTeam', 'AwayTeam'}
    if path != 'fixtures.csv':
        required.update(['FTHG', 'FTAG'])
    missing = required - set(raw.columns)
    if missing:
        raise ValueError(f'{path}: missing columns {sorted(missing)}; received {list(raw.columns)[:20]}')
    print(f'{path}: {len(raw)} rows; CSV schema validated')
    return raw
def merge(old, raw):
    teams = set(old.HomeTeam)|set(old.AwayTeam)
    new = raw.loc[raw.Div.eq('E0'), COLS].dropna(subset=['FTHG','FTAG']).copy()
    if new.empty or set(new.HomeTeam)|set(new.AwayTeam) != teams:
        raise ValueError('Unexpected season or team roster')
    new.Date = pd.to_datetime(new.Date, dayfirst=True, format='mixed').dt.strftime('%Y-%m-%d')
    if not new.Date.between('2026-08-01', min('2027-07-01',pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d'))).all():
        raise ValueError('Unexpected match dates')
    for c in ['FTHG','FTAG']:
        new[c] = pd.to_numeric(new[c], errors='raise')
        if not new[c].between(0,30).all() or not (new[c]%1==0).all(): raise ValueError('Invalid goals')
        new[c]=new[c].astype(int)
    if new.duplicated(KEY).any() or new.HomeTeam.eq(new.AwayTeam).any(): raise ValueError('Invalid fixtures')
    overlap=old.merge(new,on=KEY,suffixes=('_old','_new'))
    if len(overlap)<min(100,len(old)): raise ValueError('Insufficient historical overlap')
    for c in ['FTHG','FTAG']:
        if not overlap[c+'_old'].eq(overlap[c+'_new']).all(): raise ValueError('Conflicting results: manual review required')
    result=pd.concat([old,new]).drop_duplicates(KEY,keep='first').sort_values(['Date']+KEY).reset_index(drop=True)
    if len(result)>380: raise ValueError('Too many matches')
    return result

def main():
    old=pd.read_csv(ROOT/'data/current.csv'); result=merge(old,download('mmz4281/2627/E0.csv'))
    fixtures=pd.read_csv(ROOT/'data/fixtures.csv'); raw=download('fixtures.csv'); upcoming=raw.loc[raw.Div.eq('E0'),['Date']+KEY].dropna().copy()
    upcoming.Date=pd.to_datetime(upcoming.Date,dayfirst=True,format='mixed').dt.strftime('%Y-%m-%d')
    teams=set(old.HomeTeam)|set(old.AwayTeam)
    if not (set(upcoming.HomeTeam)|set(upcoming.AwayTeam)) <= teams: raise ValueError('Unexpected fixture teams')
    fixtures=pd.concat([fixtures,upcoming]).drop_duplicates(KEY,keep='last')
    played=set(zip(result.HomeTeam,result.AwayTeam))
    fixtures=fixtures[[ (h,a) not in played for h,a in zip(fixtures.HomeTeam,fixtures.AwayTeam)]].sort_values(['Date']+KEY)
    fixtures=fixtures[(fixtures.HomeTeam.eq('Man United')|fixtures.AwayTeam.eq('Man United')) & fixtures.Date.ge(pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d'))]
    if len(result)!=len(old): result.to_csv(ROOT/'data/current.csv',index=False)
    if not fixtures.reset_index(drop=True).equals(pd.read_csv(ROOT/'data/fixtures.csv').reset_index(drop=True)): fixtures.to_csv(ROOT/'data/fixtures.csv',index=False)
    print(f'New results: {len(result)-len(old)}; known upcoming United fixtures: {len(fixtures)}')
if __name__=='__main__': main()
