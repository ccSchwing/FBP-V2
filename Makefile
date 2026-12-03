build:
	rsync -a --delete src/FBPLib/ src/FBPLib-Layer/FBPLib/
	sam build

deploy:
	rsync -a --delete src/FBPLib/ src/FBPLib-Layer/FBPLib/
	sam build
	sam deploy
