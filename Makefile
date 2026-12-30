
INSTALL_WRAPPER =
LIB_PREFIX = $(shell python2-config --prefix)/lib/python2.7


.PHONY: default
default:
	@echo "maybe interested in: install, install-libs, locales"
	@false


.PHONY: install
install: install-libs install-locales install-desktop-files install-emlv-filters
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership gemlv /usr/bin/
	$(INSTALL_WRAPPER) ln -snvf gemlv /usr/bin/gemlv-compose
	$(INSTALL_WRAPPER) ln -snvf gemlv /usr/bin/gemlv-mailto
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership emlv-report /usr/bin/
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership gemlv-report /usr/bin/
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership gemlv-report-spam /usr/bin/
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership gemlv-report-ham /usr/bin/
	$(INSTALL_WRAPPER) mkdir -p /usr/libexec/gemlv
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership scan-participants /usr/libexec/gemlv/
	$(INSTALL_WRAPPER) mkdir -p /usr/libexec/gemlv/mailto-progs
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership mailto-progs/kmail /usr/libexec/gemlv/mailto-progs/
	
	$(INSTALL_WRAPPER) mkdir -p /etc/gemlv
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership filters.ini /etc/gemlv/
	
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership emlv /usr/bin/
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership emlv-filter /usr/bin/

	$(INSTALL_WRAPPER) mkdir -p /usr/share/doc/gemlv
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership LICENSE /usr/share/doc/gemlv/
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership README.md /usr/share/doc/gemlv/
	
	git describe --tags --always | $(INSTALL_WRAPPER) tee /usr/share/doc/gemlv/VERSION
	git show -s --format=%H | $(INSTALL_WRAPPER) tee /usr/share/doc/gemlv/COMMIT


DESKTOP_FILES = \
  usr/share/applications/gemlv.desktop \
  usr/share/applications/gemlv-edit.desktop \
  usr/share/applications/gemlv-sendto.desktop \
  usr/share/applications/gemlv-mailto.desktop \
  usr/share/xfce4/helpers/gemlv.desktop \
  usr/share/menu/gemlv
DESKTOP_FILE_TARGETS = $(addprefix /,$(DESKTOP_FILES))

.PHONY: install-desktop-files
install-desktop-files: $(DESKTOP_FILE_TARGETS)
	$(INSTALL_WRAPPER) update-desktop-database
	! type update-menus || $(INSTALL_WRAPPER) update-menus
$(DESKTOP_FILE_TARGETS): /%: %
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership $< $@

/usr/share/xfce4/helpers/gemlv.desktop: | /usr/share/xfce4/helpers
/usr/share/xfce4/helpers:
	$(INSTALL_WRAPPER) mkdir -p $@

LIB_FILES = $(shell find lib/gemlv/ -name '*.py' -printf '%P ')
LIB_TARGETS = $(addprefix $(LIB_PREFIX)/gemlv/,$(LIB_FILES))

.PHONY: install-libs
install-libs: $(LIB_TARGETS)
$(LIB_TARGETS): | $(LIB_PREFIX)/gemlv
$(LIB_PREFIX)/gemlv:
	$(INSTALL_WRAPPER) mkdir -p $@
$(LIB_TARGETS): $(LIB_PREFIX)/gemlv/%: lib/gemlv/%
	$(INSTALL_WRAPPER) rsync -Pviltx --mkpath $< $@


I18N_FILES = $(patsubst %.po,%.mo,$(wildcard usr/share/locale/*/LC_MESSAGES/gemlv.po))

.PHONY: locales
locales: $(I18N_FILES)
$(I18N_FILES): %.mo: %.po
	msgfmt -o $@ $<

I18N_TARGETS = $(addprefix /,$(I18N_FILES))

.PHONY: install-locales
install-locales: $(I18N_TARGETS)
$(I18N_TARGETS): /%: %
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership $< $@

EMLV_FILTER_SOURCE_PREFIX = emlv-filters
EMLV_FILTER_TARGET_PREFIX = /etc/emlv/filter
EMLV_FILTER_SOURCES = $(shell git ls-files $(EMLV_FILTER_SOURCE_PREFIX))
EMLV_FILTER_TARGETS = $(addprefix $(EMLV_FILTER_TARGET_PREFIX)/,$(EMLV_FILTER_SOURCES:$(EMLV_FILTER_SOURCE_PREFIX)/%=%))

.PHONY: install-emlv-filters
install-emlv-filters: $(EMLV_FILTER_TARGETS)
$(EMLV_FILTER_TARGETS): $(EMLV_FILTER_TARGET_PREFIX)/%: $(EMLV_FILTER_SOURCE_PREFIX)/% | $(EMLV_FILTER_TARGET_PREFIX)
	$(INSTALL_WRAPPER) cp -v --no-preserve=ownership $< $@
$(EMLV_FILTER_TARGET_PREFIX):
	$(INSTALL_WRAPPER) mkdir -p $@

.PHONY: uninstall-emlv-filters
uninstall-emlv-filters:
	-$(INSTALL_WRAPPER) rm $(EMLV_FILTER_TARGETS)
	$(INSTALL_WRAPPER) rmdir $(EMLV_FILTER_TARGET_PREFIX)


.PHONY: uninstall
uninstall: uninstall-emlv-filters
	[ ! -e /usr/share/applications/gemlv.desktop ] || $(INSTALL_WRAPPER) rm -v /usr/share/applications/gemlv.desktop
	[ ! -e /usr/share/applications/gemlv-compose.desktop ] || $(INSTALL_WRAPPER) rm -v /usr/share/applications/gemlv-compose.desktop
	[ ! -e /usr/share/xfce4/helpers/gemlv.desktop ] || $(INSTALL_WRAPPER) rm -v /usr/share/xfce4/helpers/gemlv.desktop
	[ ! -e /usr/share/menu/gemlv ] || $(INSTALL_WRAPPER) rm -v /usr/share/menu/gemlv
	
	[ ! -e /usr/bin/gemlv ] || $(INSTALL_WRAPPER) rm -v /usr/bin/gemlv
	[ ! -e /usr/bin/gemlv-compose ] || $(INSTALL_WRAPPER) rm -v /usr/bin/gemlv-compose
	[ ! -e /usr/bin/gemlv-mailto ] || $(INSTALL_WRAPPER) rm -v /usr/bin/gemlv-mailto
	[ ! -e /usr/bin/emlv-report ] || $(INSTALL_WRAPPER) rm -v /usr/bin/emlv-report
	[ ! -e /usr/bin/gemlv-report ] || $(INSTALL_WRAPPER) rm -v /usr/bin/gemlv-report
	[ ! -e /usr/bin/gemlv-report-spam ] || $(INSTALL_WRAPPER) rm -v /usr/bin/gemlv-report-spam
	[ ! -e /usr/bin/gemlv-report-ham ] || $(INSTALL_WRAPPER) rm -v /usr/bin/gemlv-report-ham
	[ ! -e /usr/libexec/gemlv/scan-participants ] || $(INSTALL_WRAPPER) rm -v /usr/libexec/gemlv/scan-participants
	[ ! -e /usr/libexec/gemlv/mailto-progs/kmail ] || $(INSTALL_WRAPPER) rm -v /usr/libexec/gemlv/mailto-progs/kmail
	-$(INSTALL_WRAPPER) rmdir -v /usr/libexec/gemlv/mailto-progs
	-$(INSTALL_WRAPPER) rmdir -v /usr/libexec/gemlv
	[ ! -e $(LIB_PREFIX)/gemlv/ ] || $(INSTALL_WRAPPER) rm -v -r $(LIB_PREFIX)/gemlv/
	
	[ ! -e /etc/gemlv/filters.ini ] || $(INSTALL_WRAPPER) rm -v /etc/gemlv/filters.ini
	[ ! -e /etc/gemlv ] || $(INSTALL_WRAPPER) rmdir -v /etc/gemlv
	
	[ ! -e /usr/bin/emlv ] || $(INSTALL_WRAPPER) rm -v /usr/bin/emlv
	[ ! -e /usr/bin/emlv-filter ] || $(INSTALL_WRAPPER) rm -v /usr/bin/emlv-filter
	
	[ ! -e /usr/share/doc/gemlv/LICENSE ] || $(INSTALL_WRAPPER) rm -v /usr/share/doc/gemlv/LICENSE
	[ ! -e /usr/share/doc/gemlv/README.md ]  || $(INSTALL_WRAPPER) rm -v /usr/share/doc/gemlv/README.md
	[ ! -e /usr/share/doc/gemlv/VERSION ] || $(INSTALL_WRAPPER) rm -v /usr/share/doc/gemlv/VERSION
	[ ! -e /usr/share/doc/gemlv/COMMIT ]  || $(INSTALL_WRAPPER) rm -v /usr/share/doc/gemlv/COMMIT
	[ ! -e /usr/share/doc/gemlv/ ] || $(INSTALL_WRAPPER) rmdir -v /usr/share/doc/gemlv/
	
	$(INSTALL_WRAPPER) rm -v /usr/share/locale/*/LC_MESSAGES/gemlv.mo


.PHONY: install-for-user
install-for-user:
	cp usr/share/applications/gemlv.desktop ~/.local/share/applications/
	cp usr/share/applications/gemlv-compose.desktop ~/.local/share/applications/
	update-desktop-database ~/.local/share/applications/
	mkdir -p ~/.config/gemlv/
	cp filters.ini ~/.config/gemlv/


.PHONY: uninstall-for-user
uninstall-for-user:
	[ ! -e ~/.local/share/applications/gemlv-compose.desktop ] || rm ~/.local/share/applications/gemlv-compose.desktop
	[ ! -e ~/.local/share/applications/gemlv.desktop ] || rm ~/.local/share/applications/gemlv.desktop
	update-desktop-database ~/.local/share/applications/
	[ ! -e ~/.config/gemlv/filters.ini ] || rm ~/.config/gemlv/filters.ini



# TODO extend these:

.PHONY: try-satisfy-dependencies-for-user
try-satisfy-dependencies-for-user:
	python2.7 -m pip install --user python-magic

.PHONY: try-satisfy-dependencies
try-satisfy-dependencies:
	$(INSTALL_WRAPPER) apt install razor pyzor bogofilter
	$(INSTALL_WRAPPER) python2.7 -m pip install python-magic
