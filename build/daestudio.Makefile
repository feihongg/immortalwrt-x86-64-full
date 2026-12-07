include $(TOPDIR)/rules.mk

PKG_NAME:=luci-app-daed-next
PKG_VERSION:=2.0.9
PKG_RELEASE:=2
PKG_SOURCE:=daed-next-offline-x86_64.tar.gz
PKG_SOURCE_URL:=https://github.com/skylink9119/DaeStudio/releases/download/v2.0.9/
PKG_HASH:=7906769a1c4a4b57205f95ba95462d2109e51ccde6a681cf9b22d93dd1c732ee
PKG_BUILD_DIR:=$(BUILD_DIR)/daestudio-$(PKG_VERSION)
PKG_LICENSE:=MIT AGPL-3.0-only
PKG_LICENSE_FILES:=LICENSE runtime/DAE-LICENSE

include $(INCLUDE_DIR)/package.mk
RSTRIP:=:

define Package/luci-app-daed-next
  SECTION:=luci
  CATEGORY:=LuCI
  SUBMENU:=3. Applications
  TITLE:=DaeStudio control panel
  DEPENDS:=@TARGET_x86_64 +luci-base +ca-bundle +ip-full +kmod-sched-bpf +kmod-veth +v2ray-geoip +v2ray-geosite
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
	$(TAR) -xzf $(DL_DIR)/$(PKG_SOURCE) -C $(PKG_BUILD_DIR) --strip-components=1
endef

define Build/Compile
endef

define Package/luci-app-daed-next/conffiles
/etc/dae/config.dae
/etc/config/dae-next
/etc/dae/daed-next/
endef

define Package/luci-app-daed-next/install
	$(INSTALL_DIR) $(1)/usr/bin $(1)/etc/init.d $(1)/etc/config $(1)/etc/dae/daed-next
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/daed-next-linux-amd64 $(1)/usr/bin/daed-next
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/runtime/dae-linux-amd64 $(1)/usr/bin/dae-next
	$(INSTALL_BIN) ./files/daed-next.init $(1)/etc/init.d/daed-next
	$(INSTALL_BIN) ./files/dae-next.init $(1)/etc/init.d/dae-next
	$(INSTALL_CONF) ./files/dae-next.config $(1)/etc/config/dae-next
	$(INSTALL_CONF) ./files/config.dae $(1)/etc/dae/config.dae
	$(INSTALL_DIR) $(1)/usr/share/luci/menu.d $(1)/usr/share/rpcd/acl.d $(1)/www/luci-static/resources/view/daed-next
	$(INSTALL_DATA) ./files/menu.json $(1)/usr/share/luci/menu.d/luci-app-daed-next.json
	$(INSTALL_DATA) ./files/acl.json $(1)/usr/share/rpcd/acl.d/luci-app-daed-next.json
	$(INSTALL_DATA) ./files/view.js $(1)/www/luci-static/resources/view/daed-next/main.js
	$(INSTALL_DIR) $(1)/usr/share/doc/daestudio
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/LICENSE $(1)/usr/share/doc/daestudio/LICENSE
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/runtime/DAE-LICENSE $(1)/usr/share/doc/daestudio/DAE-LICENSE
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/runtime/CORE-NOTICE.txt $(1)/usr/share/doc/daestudio/CORE-NOTICE.txt
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/runtime/dae-core.json $(1)/usr/share/doc/daestudio/dae-core.json
endef

$(eval $(call BuildPackage,luci-app-daed-next))
