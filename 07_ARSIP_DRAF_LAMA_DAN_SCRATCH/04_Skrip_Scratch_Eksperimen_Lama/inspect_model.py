import ast, sys
sys.stdout.reconfigure(encoding='utf-8')

with open(r'd:\SKRIPSI INFORMATIKA\train_and_save_final_65_features_model.py', 'r', encoding='utf-8') as f:
    code = f.read()

tree = ast.parse(code)
for node in ast.walk(tree):
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == 'CANONICAL_FEATURES_65':
                feats = [elt.value for elt in node.value.elts if isinstance(elt, ast.Constant)]
                print(f"Total features: {len(feats)}")
                for i, feat in enumerate(feats, 1):
                    print(f"{i}. {feat}")
