build:
	rsync -a --delete src/FBPLib/ src/FBPLib-Layer/FBPLib/
	sam build --parallel --no-cached

deploy:
	rsync -a --delete src/FBPLib/ src/FBPLib-Layer/FBPLib/
	sam build --parallel --no-cached
	sam deploy
