# Outlet pin visibility

Contract checkpoint `9e40cec577188a38fb0e5fcbabc7210e1f995084` precedes the controller change.

The existing IconLayer now uses the atlas alpha mask and a constant hot pink
tint. The controller test failed against the blue pin and passed after the
change. Lint, bundle generation, 1,145 Jest tests and 9 Node tests passed.
The container lacked comrak. The local environment passed 14 focused outlet
tests with the pinned comrak-ext and python-multipart packages in a temporary
directory. Chromium rendered hot pink pixels at the same location on both
the initial channel network and the delineated map at zoom 11.
