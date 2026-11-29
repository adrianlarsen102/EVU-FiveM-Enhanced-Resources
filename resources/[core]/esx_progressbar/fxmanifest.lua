-- SPDX-License-Identifier: GPL-3.0-only
-- Copyright (C) 2022-2026 ESX Framework

fx_version 'cerulean'

game 'gta5'
author 'ESX-Framework'
description 'A beautiful and simple NUI progress bar for ESX'
version '1.16.3'
lua54 'yes'

shared_script '@esx_lib/imports.lua'
shared_script '@es_extended/imports.lua'
client_scripts { 'Progress.lua' }
ui_page 'nui/index.html'

files {
    'nui/index.html',
    'nui/js/*.js',
    'nui/css/*.css',
}

-- EVU: explicitly declare directly imported resources.
dependency 'esx_lib'
dependency 'es_extended'
