build:
	rsync -a --delete src/FBPLib/ src/FBPLib-Layer/FBPLib/
	sam build --parallel

deploy:
	rsync -a --delete src/FBPLib/ src/FBPLib-Layer/FBPLib/
	sam build --parallel
	sam deploy
