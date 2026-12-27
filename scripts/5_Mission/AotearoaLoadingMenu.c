// The in-mission loading menu picks its background from GetRandomLoadingBackground().
// DayZ 1.30 also leaves loading_screen_3 on imageTexture, so the custom image has
// to replace the mask and become the active image.
modded class LoadingMenu
{
	override Widget Init()
	{
		Widget root = super.Init();
		if (m_image)
			AotearoaApplyLoadingBackground(m_image, AotearoaLoadingBackground());
		return root;
	}
};
