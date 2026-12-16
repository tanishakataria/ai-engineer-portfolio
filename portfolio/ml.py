"""Reproducible data pipeline, evaluation and batch inference."""
import numpy as np
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, confusion_matrix

class InferencePipeline:
    def __init__(self):
        data = load_iris()
        self.names = data.target_names.tolist()
        X_train,X_test,y_train,y_test=train_test_split(data.data,data.target,test_size=.25,random_state=42,stratify=data.target)
        self.pipeline=Pipeline([("scale",StandardScaler()),("classifier",LogisticRegression(max_iter=500,random_state=42))])
        self.pipeline.fit(X_train,y_train)
        self.metrics={"accuracy":float(accuracy_score(y_test,self.pipeline.predict(X_test))),"train_records":len(X_train),"test_records":len(X_test),"classes":self.names,"confusion_matrix":confusion_matrix(y_test,self.pipeline.predict(X_test)).tolist()}
    def predict(self, samples):
        X=np.asarray(samples,dtype=float)
        if X.ndim != 2 or X.shape[1]!=4 or not len(X) or len(X)>100 or not np.isfinite(X).all() or (X<=0).any():
            raise ValueError("Provide 1–100 rows of four positive finite flower measurements.")
        probabilities=self.pipeline.predict_proba(X)
        labels=self.pipeline.predict(X)
        return [{"label":self.names[int(label)],"confidence":round(float(probabilities[i,label]),4),"probabilities":{name:round(float(probabilities[i,j]),4) for j,name in enumerate(self.names)}} for i,label in enumerate(labels)]

if __name__=="__main__":
    import argparse,json
    p=argparse.ArgumentParser(description="Train and evaluate Iris classifier; optionally predict one flower.")
    p.add_argument("--sample",nargs=4,type=float)
    a=p.parse_args(); model=InferencePipeline()
    print(json.dumps({"metrics":model.metrics,"predictions":model.predict([a.sample]) if a.sample else []},indent=2))
