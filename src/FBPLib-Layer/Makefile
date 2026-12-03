build-FBPLibLayer:
	python3.12 -m pip install -r requirements.txt -t $(ARTIFACTS_DIR)/python
	cp -r FBPLib $(ARTIFACTS_DIR)/python/FBPLib
	rm -f $(ARTIFACTS_DIR)/python/six.py
	rm -rf $(ARTIFACTS_DIR)/python/six-*.dist-info
