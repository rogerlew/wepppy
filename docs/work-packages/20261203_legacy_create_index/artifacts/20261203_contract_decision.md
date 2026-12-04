# Legacy create page

Starting revision `7d7b2cee4`. The operator requested a notice recommending
Config Builder and removal of the ned1/2016 and WhiteboxTools shortcuts.
The [catalog contract](../../../schemas/project-creation-policy.md#legacy-configuration-catalog)
records the presentation change. Implementation is pending. The catalog
currently offers three actions per config. Existing projects need the config
identifiers, and the default create form already supplies the desired action.

The login requirement documented in the [CAP guide](../../../ui-docs/cap-js-captcha-auth.md),
the rq-engine POST and token contract, and config files are unaffected.
Security impact is low. Verify the rendered notice, builder URL, one form per
config, escaped token, and absence of override fields for a signed-in user.

Two independent read-only reviewers confirmed the audience, access and render
criteria. Both requested clarification of the opening scope statement. It now
distinguishes anonymous creation policy from catalog presentation.
