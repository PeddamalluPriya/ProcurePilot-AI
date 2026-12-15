"""Train and evaluate a procurement sentence-transformer on labelled pairs.

Run from project root:
  python scripts/train_finetuned_model.py
Optional:
  python scripts/train_finetuned_model.py --epochs 2 --batch-size 16

The held-out test set is used once for final reporting. The threshold is chosen
on the validation set. All data here is synthetic/demo data, not market evidence.
"""
from __future__ import annotations
import argparse, json, random
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from sentence_transformers import SentenceTransformer, InputExample, losses
from torch.utils.data import DataLoader

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_DATA=ROOT/'data/generated/product_matching_pairs_5000.csv'
MODEL_NAME='sentence-transformers/all-MiniLM-L6-v2'
SEED=42

def metric(y,scores,threshold):
    pred=(np.asarray(scores)>=threshold).astype(int)
    return {'threshold':float(threshold),'accuracy':float(accuracy_score(y,pred)),
      'precision':float(precision_score(y,pred,zero_division=0)),
      'recall':float(recall_score(y,pred,zero_division=0)),
      'f1':float(f1_score(y,pred,zero_division=0)),
      'roc_auc':float(roc_auc_score(y,scores)) if len(np.unique(y))==2 else None,
      'confusion_matrix':confusion_matrix(y,pred,labels=[0,1]).tolist()}

def best_threshold(y,scores):
    candidates=np.linspace(0.05,0.95,91)
    return float(max(candidates,key=lambda t:f1_score(y,np.asarray(scores)>=t,zero_division=0)))

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--data',type=Path,default=DEFAULT_DATA)
    ap.add_argument('--epochs',type=int,default=2); ap.add_argument('--batch-size',type=int,default=16)
    ap.add_argument('--learning-rate',type=float,default=2e-5); args=ap.parse_args()
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
    if torch.cuda.is_available(): torch.cuda.manual_seed_all(SEED)
    df=pd.read_csv(args.data).dropna(subset=['description_a','description_b','same_product']).copy()
    df['description_a']=df.description_a.astype(str).str.lower().str.replace(r'\s+',' ',regex=True).str.strip()
    df['description_b']=df.description_b.astype(str).str.lower().str.replace(r'\s+',' ',regex=True).str.strip()
    df['same_product']=df.same_product.astype(int)
    if not set(df.same_product.unique()).issubset({0,1}) or df.same_product.nunique()!=2: raise ValueError('same_product must contain both binary labels 0 and 1.')
    # Canonical unordered-pair deduplication and conflicting-label guard.
    df['pair_key']=df.apply(lambda r:' [PAIR] '.join(sorted([r.description_a,r.description_b])),axis=1)
    conflicts=df.groupby('pair_key').same_product.nunique()
    if (conflicts>1).any(): raise ValueError(f'{int((conflicts>1).sum())} pairs have conflicting labels; inspect before training.')
    df=df.drop_duplicates('pair_key').reset_index(drop=True)
    train_val,test=train_test_split(df,test_size=.15,random_state=SEED,stratify=df.same_product)
    train,val=train_test_split(train_val,test_size=.1764706,random_state=SEED,stratify=train_val.same_product) # approx 70/15/15 overall
    train=train.reset_index(drop=True); val=val.reset_index(drop=True); test=test.reset_index(drop=True)
    print(f'Dataset={len(df)} | train={len(train)} | validation={len(val)} | test={len(test)} | device={"cuda" if torch.cuda.is_available() else "cpu"}')
    # TF-IDF pair-classification baseline; fit only on training data.
    from sklearn.pipeline import make_pipeline
    from sklearn.linear_model import LogisticRegression
    train_pairs=(train.description_a+' [SEP] '+train.description_b).tolist()
    val_pairs=(val.description_a+' [SEP] '+val.description_b).tolist()
    test_pairs=(test.description_a+' [SEP] '+test.description_b).tolist()
    tfidf=make_pipeline(TfidfVectorizer(ngram_range=(1,2),min_df=1,sublinear_tf=True),LogisticRegression(max_iter=2000,class_weight='balanced',random_state=SEED))
    tfidf.fit(train_pairs,train.same_product)
    tfidf_val=tfidf.predict_proba(val_pairs)[:,1]; tfidf_threshold=best_threshold(val.same_product.to_numpy(),tfidf_val)
    tfidf_test=tfidf.predict_proba(test_pairs)[:,1]
    # Original pretrained embedding baseline.
    device='cuda' if torch.cuda.is_available() else 'cpu'
    base=SentenceTransformer(MODEL_NAME,device=device)
    def scores(model,frame):
        a=model.encode(frame.description_a.tolist(),convert_to_numpy=True,normalize_embeddings=True,show_progress_bar=True)
        b=model.encode(frame.description_b.tolist(),convert_to_numpy=True,normalize_embeddings=True,show_progress_bar=True)
        return np.sum(a*b,axis=1)
    pre_val=scores(base,val); pre_threshold=best_threshold(val.same_product.to_numpy(),pre_val)
    pre_test=scores(base,test)
    # Supervised fine-tuning. Model starts from original pretrained checkpoint.
    examples=[InputExample(texts=[r.description_a,r.description_b],label=float(r.same_product)) for r in train.itertuples()]
    loader=DataLoader(examples,shuffle=True,batch_size=args.batch_size)
    model=SentenceTransformer(MODEL_NAME,device=device)
    loss=losses.CosineSimilarityLoss(model)
    warmup=max(1,int(len(loader)*args.epochs*.1))
    model.fit(train_objectives=[(loader,loss)],epochs=args.epochs,warmup_steps=warmup,
      optimizer_params={'lr':args.learning_rate},show_progress_bar=True,use_amp=torch.cuda.is_available())
    ft_val=scores(model,val); ft_threshold=best_threshold(val.same_product.to_numpy(),ft_val)
    ft_test=scores(model,test)
    results={'dataset':str(args.data),'dataset_rows_after_deduplication':len(df),
      'split':{'train':len(train),'validation':len(val),'test':len(test),'seed':SEED},
      'class_counts':{str(int(k)):int(v) for k,v in df.same_product.value_counts().sort_index().items()},
      'base_model':MODEL_NAME,'fine_tuning':{'epochs':args.epochs,'batch_size':args.batch_size,'learning_rate':args.learning_rate,'loss':'CosineSimilarityLoss'},
      'validation_thresholds':{'tfidf':tfidf_threshold,'pretrained':pre_threshold,'fine_tuned':ft_threshold},
      'held_out_test':{'TF-IDF':metric(test.same_product.to_numpy(),tfidf_test,tfidf_threshold),
        'Pretrained Sentence Transformer':metric(test.same_product.to_numpy(),pre_test,pre_threshold),
        'Fine-tuned Sentence Transformer':metric(test.same_product.to_numpy(),ft_test,ft_threshold)},
      'limitations':['Synthetic labelled data; not evidence of real supplier-market performance.','Thresholds selected on validation data; test set held out until final evaluation.','Hard procurement specifications must still be checked independently.']}
    out=ROOT/'artifacts/deep_learning'; out.mkdir(parents=True,exist_ok=True)
    model_path=out/'fine_tuned_sentence_transformer'; model.save(str(model_path))
    (out/'experiment_report.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    pd.DataFrame([{'model':k,**v} for k,v in results['held_out_test'].items()]).to_csv(out/'held_out_test_comparison.csv',index=False)
    (out/'active_model.json').write_text(json.dumps({'model_path':str(model_path.relative_to(ROOT)),'threshold':ft_threshold,'base_model':MODEL_NAME},indent=2),encoding='utf-8')
    print(json.dumps(results,indent=2)); print(f'\nSaved fine-tuned checkpoint: {model_path}')

if __name__=='__main__': main()
